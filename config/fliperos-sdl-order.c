/* fliperos-sdl-order: carregada (LD_PRELOAD) nos programas que dao o jogador N
 * ao N-esimo controle que o SDL lista, com o SDL deles carregado como
 * biblioteca (hoje o Neo Geo Launcher, config/fliperos-neogeo-launcher). Ele
 * abre o controle de cada SDL_CONTROLLERDEVICEADDED no primeiro jogador livre,
 * e esses eventos chegam na ordem dos indices do SDL: os com fio antes, os
 * Bluetooth depois. O fliperos-buttons reorder so reordena os USB, entao um
 * 8BitDo Bluetooth posto como P1 no Setup virava o P3 do jogo, com os botoes
 * do painel de quem era o P1 (visto no gabinete em 2026-12-12).
 *
 * FLIPEROS_PAD_ORDER traz os GUIDs dos controles na ordem dos jogadores
 * (fliperos-buttons list, separados por virgula). Aqui o K-esimo controle que
 * o programa pede abre o K-esimo dessa ordem; os que nao estao nela vem
 * depois, na ordem do SDL. O GUID e comparado so no barramento, fabricante e
 * produto: o CRC do nome e o byte do driver mudam entre versoes do SDL e com
 * o HIDAPI (que o SDL do programa pode ter ligado). Dois iguais (dois Xbox)
 * ficam na ordem do SDL entre si.
 *
 * Um controle ligado depois (com o jogo aberto) cujo par ja esta aberto abre
 * ele mesmo, sem trocar.
 *
 * Compilada pelo config/fliperos-deflicker-build (libfliperos-sdl-order.so). */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define MAX_PADS 32

typedef struct { uint8_t data[16]; } guid_t;

static int (*num_joysticks)(void);
static int (*is_controller)(int);
static guid_t (*device_guid)(int);
static int32_t (*device_instance)(int);
static void *(*from_instance)(int32_t);
static void *(*real_open)(int);

static int load(void)
{
    if (real_open)
        return 1;
    num_joysticks = (int (*)(void))dlsym(RTLD_NEXT, "SDL_NumJoysticks");
    is_controller = (int (*)(int))dlsym(RTLD_NEXT, "SDL_IsGameController");
    device_guid = (guid_t (*)(int))dlsym(RTLD_NEXT, "SDL_JoystickGetDeviceGUID");
    device_instance = (int32_t (*)(int))dlsym(RTLD_NEXT, "SDL_JoystickGetDeviceInstanceID");
    from_instance = (void *(*)(int32_t))dlsym(RTLD_NEXT, "SDL_GameControllerFromInstanceID");
    real_open = (void *(*)(int))dlsym(RTLD_NEXT, "SDL_GameControllerOpen");
    return real_open != NULL;
}

/* A chave do GUID: barramento (bytes 0-1), fabricante (4-5), produto (8-9). */
static void key_of(const uint8_t *g, uint8_t key[6])
{
    key[0] = g[0]; key[1] = g[1];
    key[2] = g[4]; key[3] = g[5];
    key[4] = g[8]; key[5] = g[9];
}

static int hexval(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

/* As chaves de FLIPEROS_PAD_ORDER; devolve quantas. */
static int wanted(uint8_t keys[][6], int max)
{
    const char *s = getenv("FLIPEROS_PAD_ORDER");
    int n = 0;
    while (s && *s && n < max) {
        uint8_t g[16];
        int ok = 1;
        for (int i = 0; i < 16; i++) {
            int hi = hexval(s[2 * i]), lo = hi < 0 ? -1 : hexval(s[2 * i + 1]);
            if (hi < 0 || lo < 0) { ok = 0; break; }
            g[i] = (uint8_t)(hi << 4 | lo);
        }
        if (ok)
            key_of(g, keys[n++]);
        s = strchr(s, ',');
        if (s)
            s++;
    }
    return n;
}

/* order_pads: os indices dos controles do SDL (ctrl, na ordem dele) e a mesma
 * lista na ordem dos jogadores (sorted). Devolve quantos. */
static int order_pads(int ctrl[], int sorted[])
{
    uint8_t keys[MAX_PADS][6], have[MAX_PADS][6];
    int used[MAX_PADS] = {0}, n = 0, m, w, total = num_joysticks();

    for (int i = 0; i < total && n < MAX_PADS; i++) {
        if (is_controller && !is_controller(i))
            continue;
        guid_t g = device_guid(i);
        key_of(g.data, have[n]);
        ctrl[n++] = i;
    }
    w = wanted(keys, MAX_PADS);
    m = 0;
    for (int k = 0; k < w; k++)
        for (int j = 0; j < n; j++)
            if (!used[j] && !memcmp(keys[k], have[j], 6)) {
                used[j] = 1;
                sorted[m++] = ctrl[j];
                break;
            }
    for (int j = 0; j < n; j++)
        if (!used[j])
            sorted[m++] = ctrl[j];
    return n;
}

void *SDL_GameControllerOpen(int index)
{
    int ctrl[MAX_PADS], sorted[MAX_PADS], n, target = index;

    if (!load())
        return NULL;
    if (num_joysticks && device_guid && getenv("FLIPEROS_PAD_ORDER")) {
        n = order_pads(ctrl, sorted);
        for (int k = 0; k < n; k++)
            if (ctrl[k] == index) {
                target = sorted[k];
                break;
            }
        /* O par ja aberto (um controle ligado com o jogo aberto): o pedido. */
        if (target != index && device_instance && from_instance && from_instance(device_instance(target)))
            target = index;
    }
    return real_open(target);
}
