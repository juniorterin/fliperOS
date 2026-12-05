//! crtshader PRESET IN_WxIN_H OUT_WxOUT_H [param=valor,...]
//!
//! Le quadros RGBA crus (IN_W*IN_H*4 bytes cada) do stdin, passa cada um pelo
//! preset .slangp do RetroArch (librashader, runtime wgpu) e escreve quadros
//! RGBA crus de OUT_W*OUT_H no stdout. O shader e compilado uma vez so e o
//! contador de quadros anda, como no RetroArch (historico, ruido do NTSC).
//! Feito a partir do src/render/wgpu.rs do librashader-cli.
use anyhow::{anyhow, Context, Result};
use librashader::presets::{ShaderFeatures, ShaderPreset};
use librashader::runtime::wgpu::{FilterChain, FilterChainOptions, FrameOptions, WgpuOutputView};
use librashader::runtime::{FilterChainParameters, Viewport};
use std::io::{BufWriter, Read, Write};
use std::sync::mpsc;

fn size(s: &str) -> Result<(u32, u32)> {
    let (w, h) = s.split_once('x').ok_or(anyhow!("tamanho WxH: {s}"))?;
    Ok((w.parse()?, h.parse()?))
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 4 {
        return Err(anyhow!("uso: crtshader PRESET IN_WxIN_H OUT_WxOUT_H [param=valor,...]"));
    }
    let (iw, ih) = size(&args[2])?;
    let (ow, oh) = size(&args[3])?;

    let instance = wgpu::Instance::default();
    let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions::default()))?;
    eprintln!("crtshader: {}", adapter.get_info().name);
    let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_features: wgpu::Features::ADDRESS_MODE_CLAMP_TO_BORDER
            | wgpu::Features::PIPELINE_CACHE
            | wgpu::Features::TEXTURE_ADAPTER_SPECIFIC_FORMAT_FEATURES
            | wgpu::Features::FLOAT32_FILTERABLE,
        required_limits: wgpu::Limits::default(),
        ..Default::default()
    }))?;

    let features = ShaderFeatures::ORIGINAL_ASPECT_UNIFORMS | ShaderFeatures::FRAMETIME_UNIFORMS;
    let preset = ShaderPreset::try_parse(&args[1], features).context("preset")?;
    let mut chain = FilterChain::load_from_preset(
        preset,
        &device,
        &queue,
        Some(&FilterChainOptions { force_no_mipmaps: false, enable_cache: true, adapter_info: None, ..Default::default() }),
    )?;
    if let Some(params) = args.get(4) {
        let p = chain.parameters();
        for kv in params.split(',').filter(|s| !s.is_empty()) {
            let (k, v) = kv.split_once('=').ok_or(anyhow!("parametro nome=valor: {kv}"))?;
            p.set_parameter_value(k, v.parse()?);
        }
    }

    let fmt = wgpu::TextureFormat::Rgba8Unorm;
    let input = device.create_texture(&wgpu::TextureDescriptor {
        label: None,
        size: wgpu::Extent3d { width: iw, height: ih, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: fmt,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[fmt],
    });
    let output = device.create_texture(&wgpu::TextureDescriptor {
        label: None,
        size: wgpu::Extent3d { width: ow, height: oh, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: fmt,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[fmt],
    });
    let row = (ow * 4) as usize;
    let align = wgpu::COPY_BYTES_PER_ROW_ALIGNMENT as usize;
    let padded = row + (align - row % align) % align;
    let readback = device.create_buffer(&wgpu::BufferDescriptor {
        label: None,
        size: (padded * oh as usize) as u64,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });
    let view = output.create_view(&wgpu::TextureViewDescriptor::default());
    let out_view = WgpuOutputView::new_from_raw(&view, output.size().into(), fmt);
    let viewport = Viewport::new_render_target_sized_origin(out_view, None)?;
    let options = FrameOptions { frames_per_second: 30.0, frametime_delta: 33, ..Default::default() };

    let mut stdin = std::io::stdin().lock();
    let mut stdout = BufWriter::with_capacity(row * oh as usize, std::io::stdout().lock());
    let mut frame = vec![0u8; (iw * ih * 4) as usize];
    let mut n = 0usize;
    loop {
        match stdin.read_exact(&mut frame) {
            Ok(()) => {}
            Err(e) if e.kind() == std::io::ErrorKind::UnexpectedEof => break,
            Err(e) => return Err(e.into()),
        }
        queue.write_texture(
            wgpu::TexelCopyTextureInfo { texture: &input, mip_level: 0, origin: wgpu::Origin3d::ZERO, aspect: wgpu::TextureAspect::All },
            &frame,
            wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(4 * iw), rows_per_image: None },
            input.size(),
        );
        let mut cmd = device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: None });
        chain.frame(&input, &viewport, &mut cmd, n, Some(&options))?;
        cmd.copy_texture_to_buffer(
            output.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &readback,
                layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(padded as u32), rows_per_image: None },
            },
            output.size(),
        );
        queue.submit([cmd.finish()]);
        let (tx, rx) = mpsc::channel();
        readback.slice(..).map_async(wgpu::MapMode::Read, move |r| {
            let _ = tx.send(r);
        });
        device.poll(wgpu::PollType::Wait { submission_index: None, timeout: None })?;
        rx.recv()??;
        {
            let data = readback.slice(..).get_mapped_range().map_err(|e| anyhow!("{e:?}"))?;
            for line in data.chunks(padded) {
                stdout.write_all(&line[..row])?;
            }
        }
        readback.unmap();
        n += 1;
    }
    stdout.flush()?;
    eprintln!("crtshader: {n} quadros");
    Ok(())
}
