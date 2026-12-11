'use client';

import { ArrowRight, Cable, Coins, Columns3, Cpu, Crosshair, Disc3, Globe, Network, Package, Palette, Radio, Rewind, Server, Smartphone, type LucideIcon } from 'lucide-react';
import Image from 'next/image';
import { Reveal } from '@/components/Reveal';
import { SectionHeading } from '@/components/SectionHeading';
import { TubeShot } from '@/components/TubeShot';
import { pagePath } from '@/i18n';
import { useI18n } from '@/i18n/I18nProvider';
import type { Media } from '@/lib/media';
import { HIGHLIGHT_WIDE, type HighlightId, type PageSlug } from '@/lib/site';

export type Highlight = { id: HighlightId; page: PageSlug; since?: string; beta?: boolean; media?: Media; extra?: Media };

// Sem tela para o tile, um ícone grande no lugar.
const ICON: Record<HighlightId, LucideIcon> = {
  web: Smartphone,
  multi: Columns3,
  gun: Crosshair,
  live: Radio,
  coin: Coins,
  link: Network,
  media: Disc3,
  matchmaker: Globe,
  rollback: Rewind,
  recomp: Cpu,
  themes: Palette,
  nas: Server,
  onecable: Cable,
  packages: Package,
};

// Os selos do canto: "Novo na X" e, num recurso ainda em teste, BETA.
function Badges({ item }: { item: Highlight }) {
  const { t } = useI18n();
  if (!item.since && !item.beta) return null;
  return (
    <span className="absolute top-4 right-4 z-10 flex gap-1.5">
      {item.beta ? (
        <span className="rounded-md bg-orange px-2 py-0.5 font-mono text-[10px] font-bold tracking-wider text-bg-deeper uppercase">
          {t.highlights.beta}
        </span>
      ) : null}
      {item.since ? (
        <span className="rounded-md bg-pink px-2 py-0.5 font-mono text-[10px] font-bold tracking-wider text-bg-deeper uppercase">
          {t.highlights.newIn} {item.since}
        </span>
      ) : null}
    </span>
  );
}

// Os quartos em pixel art (tools/site-art): o tile de várias telas e o do link.
const ART = ['/art/arcade-2-screens.png', '/art/arcade-3-screens.png'] as const;
const LINK_ART = ['/art/arcade-link-4.png', '/art/arcade-link-race.png'] as const;

function Visual({ item }: { item: Highlight }) {
  const { t } = useI18n();
  const Icon = ICON[item.id];
  if (item.id === 'multi' || item.id === 'link') {
    const a = t.multiMonitor.art;
    const l = t.highlights.items.link;
    const link = item.id === 'link';
    const art = link ? LINK_ART : ART;
    const alts = link ? [l.fourAlt, l.raceAlt] : [a.twoAlt, a.threeAlt];
    return (
      <span className="grid grid-cols-2 gap-1">
        {art.map((src, i) => (
          <Image
            key={src}
            src={src}
            alt={alts[i]}
            width={link ? 288 : 208}
            height={link ? 258 : 218}
            unoptimized
            className="h-auto w-full [image-rendering:pixelated]"
          />
        ))}
      </span>
    );
  }
  if (!item.media) {
    return (
      <span className="grid aspect-[4/3] w-full place-items-center rounded-xl border border-dashed border-line bg-bg-deeper/60">
        <Icon className="size-10 text-comment" aria-hidden="true" />
      </span>
    );
  }
  return <TubeShot media={item.media} sizes="(min-width: 1024px) 360px, 92vw" />;
}

// Os destaques numa grade de tiles de tamanhos diferentes: o painel web é o
// maior; cada tile leva à página do assunto.
export function Highlights({ items }: { items: Highlight[] }) {
  const { t, locale } = useI18n();
  const h = t.highlights;
  const web = items.find((i) => i.id === 'web');
  // O destaque largo (a novidade da versão) vem antes de tudo, na linha toda.
  const wide = items.filter((i) => HIGHLIGHT_WIDE.includes(i.id));
  const rest = items.filter((i) => i.id !== 'web' && !HIGHLIGHT_WIDE.includes(i.id));
  const span: Record<string, string> = {
    multi: 'md:col-span-2',
    gun: 'md:col-span-2',
    live: 'md:col-span-2',
    coin: 'md:col-span-2',
    link: 'md:col-span-2',
    media: 'md:col-span-2',
    rollback: 'md:col-span-2',
    recomp: 'md:col-span-2',
    themes: 'md:col-span-2',
    nas: 'md:col-span-2',
    onecable: 'md:col-span-2',
    packages: 'md:col-span-2',
  };
  return (
    <section id="highlights" aria-labelledby="highlights-title" className="relative py-16 sm:py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <SectionHeading id="highlights" kicker={h.kicker} title={h.title} />
        <div className="mt-14 grid gap-4 md:grid-cols-6">
          {wide.map((item) => (
            <Reveal key={item.id} className="md:col-span-6">
              <a
                href={pagePath(locale, item.page)}
                className="card group relative flex h-full flex-col gap-6 rounded-2xl p-5 sm:p-6 lg:flex-row lg:items-center"
              >
                <Badges item={item} />
                <span className="block w-full shrink-0 lg:w-[44%]">
                  <Visual item={item} />
                </span>
                <span className="flex min-w-0 flex-1 flex-col gap-3">
                  <span className="text-2xl font-semibold text-fg">{h.items[item.id].title}</span>
                  <span className="text-muted">{h.items[item.id].text}</span>
                  <span className="inline-flex items-center gap-1.5 font-mono text-sm text-cyan transition-colors group-hover:text-fg">
                    {t.nav.pages[item.page]}
                    <ArrowRight className="size-4" aria-hidden="true" />
                  </span>
                </span>
              </a>
            </Reveal>
          ))}
          {web ? (
            <Reveal className="md:col-span-4 md:row-span-2">
              <a href={pagePath(locale, web.page)} className="card group flex h-full flex-col gap-6 rounded-2xl p-5 sm:p-6 lg:flex-row lg:items-center">
                {web.media ? (
                  <span className="mx-auto block w-40 shrink-0 overflow-hidden rounded-[22px] border-[3px] border-line bg-black shadow-[0_20px_50px_-20px] shadow-black">
                    <Image src={web.media.src} alt={web.media.alt} width={780} height={1688} unoptimized className="h-auto w-full" />
                  </span>
                ) : null}
                <span className="flex min-w-0 flex-1 flex-col gap-3">
                  <span className="text-2xl font-semibold text-fg">{h.items.web.title}</span>
                  <span className="text-muted">{h.items.web.text}</span>
                  {web.extra ? (
                    <span className="block overflow-hidden rounded-lg border border-line">
                      <Image src={web.extra.src} alt={web.extra.alt} width={1280} height={800} unoptimized className="h-auto w-full" />
                    </span>
                  ) : null}
                  <span className="inline-flex items-center gap-1.5 font-mono text-sm text-cyan transition-colors group-hover:text-fg">
                    {t.nav.pages[web.page]}
                    <ArrowRight className="size-4" aria-hidden="true" />
                  </span>
                </span>
              </a>
            </Reveal>
          ) : null}
          {rest.map((item, i) => (
            <Reveal key={item.id} delay={i * 60} className={span[item.id]}>
              <a href={pagePath(locale, item.page)} className="card group relative flex h-full flex-col gap-4 rounded-2xl p-5 sm:p-6">
                <Badges item={item} />
                <Visual item={item} />
                <span className="text-xl font-semibold text-fg">{h.items[item.id].title}</span>
                <span className="text-sm leading-relaxed text-muted">{h.items[item.id].text}</span>
                <span className="mt-auto inline-flex items-center gap-1.5 font-mono text-sm text-cyan transition-colors group-hover:text-fg">
                  {t.nav.pages[item.page]}
                  <ArrowRight className="size-4" aria-hidden="true" />
                </span>
              </a>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
