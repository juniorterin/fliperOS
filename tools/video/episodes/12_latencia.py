# EP 12: Setup > System > Latency, gravado no tubo do gabinete (tube/ferec.sh
# + tube/ep12-a.txt): o modo atual e esta maquina, o Low latency (so passa por
# cima), o Check this computer e o Recommended hardware. Nada e escolhido. Os
# campos estao explicados em 01_instalacao.py; os cortes sao as marcas do
# roteiro +0,6 s. O texto sai de docs/wiki/Latency.md.

META = {
    "slug": "latencia",
    "title": ("Latency modes", "Modos de latência"),
    "tagline": ("Standard or Low latency, and a check of your computer",
                "Padrão ou Baixa latência, e um teste do seu computador"),
    "thumb": ("LATENCY", "Standard or Low latency", "Padrão ou baixa latência"),
    "thumb_at": 12.0,
    "short": (2.0, 36.4),
    "music": "Musinova - Information Flow.mp3",
    "description": (
        "Setup > System > Latency has two modes. Standard is for any machine: the kernel without the Spectre "
        "mitigations, USB controllers polled at 1000 Hz, the CPU on the performance governor while the frontend "
        "runs, GroovyMAME with lowlatency and autoframedelay, RetroArch with 2 swapchain images and no threaded "
        "video. Low latency is for modern CPUs: on top of that, full kernel preemption, the performance governor "
        "from boot, and RetroArch's automatic frame delay and preemptive frames. The same screen checks this "
        "computer (this one is an i7-870, without AVX2, so Standard is the right mode) and shows the recommended "
        "hardware for each mode.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Latency",
        "Setup > System > Latency tem dois modos. O Standard serve para qualquer máquina: o kernel sem as proteções "
        "do Spectre, os controles USB lidos a 1000 Hz, a CPU no modo performance enquanto o frontend roda, o "
        "GroovyMAME com lowlatency e autoframedelay, o RetroArch com 2 imagens na fila e sem vídeo em thread. O "
        "Low latency é para CPUs modernas: além disso, preempção total no kernel, o modo performance desde o boot, "
        "e o frame delay automático e os quadros preemptivos do RetroArch. A mesma tela testa este computador (este "
        "é um i7-870, sem AVX2, então o Standard é o modo certo) e mostra o hardware recomendado para cada modo."),
    "tags": ["latency", "inputlag", "groovymame", "retroarch", "crt", "arcade"],
}

BODY = [
    {"clip": "ep12_tube_a.mkv", "start": 1.6, "end": 11.76, "kind": "tube",
     "chapter": ("This machine", "Esta máquina"), "subs": [
        (0.3, 3.8, "Setup > System > Latency.",
         "Setup > System > Latency."),
        (4.2, 10.0, "The mode in use and this machine: CPU, cores and video card.",
         "O modo em uso e esta máquina: CPU, núcleos e placa de vídeo."),
    ]},
    {"clip": "ep12_tube_a.mkv", "start": 11.76, "end": 15.34, "kind": "tube",
     "chapter": ("The two modes", "Os dois modos"), "subs": [
        (0.2, 3.5, "Standard for any machine. Low latency for modern CPUs.",
         "Standard para qualquer máquina. Low latency para CPUs modernas."),
    ]},
    {"clip": "ep12_tube_a.mkv", "start": 15.34, "end": 25.08, "kind": "tube",
     "chapter": ("Check this computer", "Testar este computador"), "subs": [
        (0.3, 4.6, "Check this computer: does it keep up with Low latency?",
         "Check this computer: ele aguenta o Low latency?"),
        (4.8, 9.6, "An i7-870 has no AVX2: here Standard is the right mode.",
         "Um i7-870 não tem AVX2: aqui o Standard é o modo certo."),
    ]},
    {"clip": "ep12_tube_a.mkv", "start": 25.08, "end": 38.2, "kind": "tube",
     "chapter": ("Recommended hardware", "Hardware recomendado"), "subs": [
        (0.3, 5.2, "Recommended hardware: what each mode asks for.",
         "Hardware recomendado: o que cada modo pede."),
        (5.4, 10.6, "Up to the CPUs that run everything: PS2, Model 3, Dreamcast.",
         "Até as CPUs que rodam tudo: PS2, Model 3, Dreamcast."),
        (10.8, 13.0, "Nothing changed: Esc goes back.",
         "Nada mudou: Esc volta."),
    ]},
]
