/*
 * fliperos-deflicker: o filtro de flicker do entrelacado do FliperOS (Setup >
 * Video Setup > Interlace flicker filter), para qualquer emulador OpenGL.
 *
 * Carregada por LD_PRELOAD (config/fliperos-kms-run e fliperos-x11-run), ela
 * fica na troca de quadro (eglSwapBuffers no KMS, glXSwapBuffers no X): com o
 * modo de video da tela entrelacado (o DRM diz), a imagem pronta passa por um
 * filtro vertical antes de ir para a tela. Num modo entrelacado cada campo
 * mostra so as linhas pares ou as impares; uma linha fina, que so existe num
 * campo, pisca a 30 Hz. Misturar cada linha com a vizinha poe um pouco dela
 * nos dois campos: o tremor some, com um pouco menos de nitidez vertical. E
 * o "Interlaced Flicker Reduction" do RePlayOS (a textura do jogo filtrada
 * linearmente entre duas linhas), aqui na saida de qualquer programa.
 *
 * Os pesos (linha de cima, a propria, a de baixo):
 *   light   0.15 0.70 0.15
 *   medium  0.50 0.50 0.00   a media de duas linhas, como o RePlayOS
 *   strong  0.33 0.34 0.33
 *   off     nada
 * O nivel de cada programa (Setup > Video Setup > Interlaced hacks), do primeiro
 * que existir:
 *   FLIPEROS_DEFLICKER_FILE  um arquivo com o nivel, relido a cada 30
 *                            quadros (o preview, que troca o nivel na hora)
 *   FLIPEROS_DEFLICKER       o nivel
 *   deflicker_CORE=          no fliperos.conf (FLIPEROS_CONF), o core do
 *                            RetroArch aberto (pcsx_rearmed_libretro.so: pcsx_rearmed)
 *   deflicker_PROGRAMA=      o programa: FLIPEROS_DEFLICKER_APP (o nome na
 *                            tabela do fliperos-x11-run) ou o do processo
 *   deflicker=               o de todos os outros
 * Sem nenhum, medium. FLIPEROS_DEFLICKER_FORCE=1 filtra mesmo sem modo
 * entrelacado (os testes, sem DRM). O 240p nao muda: sem modo entrelacado,
 * a troca de quadro passa direto.
 *
 * A saturacao e o matiz da calibracao de cor (Setup > Video Setup > Colour
 * calibration, config/fliperos-color.c) tambem passam por aqui quando a
 * placa nao tem a matriz de cor (CTM) no hardware: color_ctm=sw no
 * fliperos.conf, com color_saturation= e color_hue=. A mesma conta do
 * fliperos-color, em qualquer modo de video. FLIPEROS_COLOR_FILE: um
 * arquivo com essas linhas, relido a cada 30 quadros (o calibrador).
 *
 * As scanlines de um monitor de 31 kHz (Setup > Video Setup > Scanlines) vao
 * na mesma passada: num jogo de 240 linhas dobrado para 480, a ultima linha da
 * tela de cada linha do jogo escurece, como o espaco entre as linhas de um tubo
 * de 15 kHz. Do fliperos.conf, so com frequency=31k: scanlines=on,
 * scanlines_strength= (0 a 100, o quanto escurece), scanlines_thickness= (10 a
 * 90, a parte escura de cada linha do jogo, que so conta com 3 ou mais linhas
 * da tela por linha do jogo), scanlines_height= (linhas da tela por linha do
 * jogo; 0 = pela altura do quadro: 480 da 2, 240 nada, como num monitor
 * tri-sync que abre o 240p nativo) e scanlines_brightness= (100 a 200, o brilho
 * que compensa o escuro). FLIPEROS_SCANLINES_FILE: um arquivo com essas linhas,
 * relido a cada 30 quadros e ligado em qualquer monitor (o preview).
 *
 * A OSD (config/fliperos-osd, volume, filtro, geometria e cores por cima do
 * jogo) tambem e desenhada aqui, antes do filtro: a imagem dela vem do arquivo
 * /run/fliperos-osd/screen (FLIPEROS_OSD_FILE), que so existe com ela aberta.
 *
 * O flash da pistola de luz (Setup > Joysticks > Light gun flash), como o
 * GCON2 FLASH do RePlayOS: no tiro de uma pistola (os eventos com
 * ID_INPUT_GUN no udev, lidos sem prender o aparelho), a tela fica clara por
 * dois quadros (pulse) ou enquanto o gatilho esta apertado (hold). Uma pistola
 * de CRT so acha a mira onde a tela tem luz: numa parte escura ela nao via
 * nada, e o tiro saia na mira guardada ou fora da tela. O driver do GunCon 2
 * espera a leitura do flash antes de soltar o tiro (flash_ms,
 * config/guncon2-patches). Do fliperos.conf: gun_flash=pulse (o padrao),
 * hold ou off, e gun_flash_level= (10 a 100, o brilho). FLIPEROS_GUN_DEVICES:
 * os eventos lidos, separados por ":" (os testes).
 *
 * O filtro da tela de LED/LCD (Setup > Video Setup > Screen filter, o
 * shader_* de lib/video.sh): com monitor=lcd e shader_preset= (um .slangp dos
 * libretro/slang-shaders) no fliperos.conf, a imagem pronta passa pelo preset
 * do RetroArch com o librashader (o pacote fliperos-librashader, aberto por
 * dlopen: sem ele, nada muda). Antes, o quadro e reduzido na mesma escala da
 * interface (theme.set_screen: a altura dividida por altura/240), e o preset
 * desenha a tela inteira dele: um shader de CRT poe uma linha por linha do
 * jogo, nao por pixel da tela. No tubo, nunca. FLIPEROS_SHADER_FILE: um
 * arquivo com a linha shader_preset= (o preview), relido a cada 30 quadros;
 * FLIPEROS_SHADER_LIB: outra biblioteca (os testes). So no OpenGL 3.3 de PC
 * (o librashader nao tem o OpenGL ES).
 *
 * O SDL e outros abrem a libGL por dlopen e pegam o glXSwapBuffers por
 * dlsym: o dlsym tambem passa por aqui. O estado do OpenGL do programa e
 * guardado e devolvido em volta do filtro.
 */
#define _GNU_SOURCE
#define GL_GLEXT_PROTOTYPES
#include <ctype.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <link.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include <linux/input.h>

#include <EGL/egl.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <GL/glx.h>
#include <xf86drm.h>
#include <xf86drmMode.h>

/* ── O dlsym de verdade ─────────────────────────────────────────── */

typedef void *(*dlsym_fn)(void *, const char *);

static dlsym_fn real_dlsym(void)
{
    static dlsym_fn fn;
    if (!fn) {
        fn = (dlsym_fn)dlvsym(RTLD_NEXT, "dlsym", "GLIBC_2.34");
        if (!fn)
            fn = (dlsym_fn)dlvsym(RTLD_NEXT, "dlsym", "GLIBC_2.2.5");
    }
    return fn;
}

/* sym NOME: a funcao da biblioteca de verdade (a proxima depois desta, ou
 * a libGL/libEGL ja carregada pelo programa). */
static void *sym(const char *name)
{
    static const char *libs[] = {"libGLX.so.0", "libGL.so.1", "libEGL.so.1", "libOpenGL.so.0", NULL};
    void *p = real_dlsym()(RTLD_NEXT, name);
    for (int i = 0; !p && libs[i]; i++) {
        void *h = dlopen(libs[i], RTLD_LAZY | RTLD_NOLOAD);
        if (h)
            p = real_dlsym()(h, name);
    }
    return p;
}

/* ── O nivel e o modo da tela ───────────────────────────────────── */

static float weights[3] = {0.5f, 0.5f, 0.0f};
static int level_off;
static int forced;

static void log_once(const char *msg)
{
    if (getenv("FLIPEROS_DEFLICKER_QUIET"))
        return;
    fprintf(stderr, "fliperos-deflicker: %s\n", msg);
}

/* As linhas "deflicker...=", "color_...=", "scanlines...=", "frequency=" e
 * "gun_flash...=" do fliperos.conf. Relidas
 * quando o arquivo muda (conf_changed): a cor mudada pelo painel web ou
 * pelo SSH com o jogo aberto vale na hora. */
static char conf_lines[8192];
static struct timespec conf_mtime;

static const char *conf_path(void)
{
    const char *conf = getenv("FLIPEROS_CONF");
    return conf ? conf : "/etc/fliperos/fliperos.conf";
}

/* conf_changed: o fliperos.conf mudou desde a ultima leitura? */
static int conf_changed(void)
{
    struct stat st;
    if (stat(conf_path(), &st))
        return 0;
    return st.st_mtim.tv_sec != conf_mtime.tv_sec || st.st_mtim.tv_nsec != conf_mtime.tv_nsec;
}

static void load_conf(void)
{
    struct stat st;
    FILE *f = fopen(conf_path(), "r");
    if (f && !fstat(fileno(f), &st))
        conf_mtime = st.st_mtim;
    char line[256];
    size_t used = 0;
    while (f && fgets(line, sizeof(line), f)) {
        size_t n = strlen(line);
        if ((strncmp(line, "deflicker", 9) && strncmp(line, "color_", 6) && strncmp(line, "scanlines", 9) &&
             strncmp(line, "frequency=", 10) && strncmp(line, "gun_flash", 9) && strncmp(line, "monitor=", 8) &&
             strncmp(line, "shader_preset=", 14)) ||
            used + n + 1 >= sizeof(conf_lines))
            continue;
        memcpy(conf_lines + used, line, n);
        used += n;
        if (line[n - 1] != '\n')
            conf_lines[used++] = '\n';
    }
    conf_lines[used] = 0;
    if (f)
        fclose(f);
}

/* lines_value LINHAS CHAVE: o valor da ultima linha "CHAVE=valor" em out; 0 se
 * nao houver a chave. conf_value: nas do fliperos.conf. */
static int lines_value(const char *lines, const char *key, char *out, size_t size)
{
    size_t k = strlen(key);
    int found = 0;
    for (const char *p = lines; *p;) {
        const char *end = strchr(p, '\n');
        if (!strncmp(p, key, k) && p[k] == '=') {
            sscanf(p + k + 1, "%31s", out);
            out[size - 1] = 0;
            found = 1;
        }
        p = end ? end + 1 : p + strlen(p);
    }
    return found;
}

static int conf_value(const char *key, char *out, size_t size)
{
    return lines_value(conf_lines, key, out, size);
}

static char app[64], core[64];

/* O core do RetroArch carregado agora (o ultimo *_libretro.so). */
static int find_core(struct dl_phdr_info *info, size_t size, void *data)
{
    (void)size;
    const char *name = info->dlpi_name, *base, *end;
    if (!name || !(end = strstr(name, "_libretro.so")))
        return 0;
    base = strrchr(name, '/');
    base = base ? base + 1 : name;
    if (end > base && (size_t)(end - base) < sizeof(core)) {
        memcpy(data, base, (size_t)(end - base));
        ((char *)data)[end - base] = 0;
    }
    return 0;
}

static void read_level(void)
{
    char value[32] = "medium", key[96];
    const char *file = getenv("FLIPEROS_DEFLICKER_FILE");
    const char *env = getenv("FLIPEROS_DEFLICKER");
    FILE *f = file ? fopen(file, "r") : NULL;
    if (f && fscanf(f, "%31s", value) == 1) {
        /* o preview */
    } else if (env) {
        snprintf(value, sizeof(value), "%s", env);
    } else {
        int found = 0;
        if (core[0]) {
            snprintf(key, sizeof(key), "deflicker_%s", core);
            found = conf_value(key, value, sizeof(value));
        }
        if (!found && app[0]) {
            snprintf(key, sizeof(key), "deflicker_%s", app);
            found = conf_value(key, value, sizeof(value));
        }
        if (!found)
            conf_value("deflicker", value, sizeof(value));
    }
    if (f)
        fclose(f);
    for (char *c = value; *c; c++)
        *c = (char)tolower((unsigned char)*c);
    level_off = 0;
    weights[0] = 0.5f, weights[1] = 0.5f, weights[2] = 0.0f;
    if (!strcmp(value, "off") || !strcmp(value, "0")) {
        level_off = 1;
    } else if (!strcmp(value, "light")) {
        weights[0] = 0.15f, weights[1] = 0.70f, weights[2] = 0.15f;
    } else if (!strcmp(value, "powervr")) {
        /* O anti-flicker do PowerVR2 (Naomi, Dreamcast): 1/4, 1/2, 1/4, simetrico, a imagem nao desce. */
        weights[0] = 0.25f, weights[1] = 0.50f, weights[2] = 0.25f;
    } else if (!strcmp(value, "strong")) {
        weights[0] = 0.33f, weights[1] = 0.34f, weights[2] = 0.33f;
    }
    if (getenv("FLIPEROS_DEFLICKER_DEBUG"))
        fprintf(stderr, "fliperos-deflicker: level %s (program %s, core %s)\n", value, app[0] ? app : "-",
                core[0] ? core : "-");
}

/* A matriz da saturacao e do matiz (por coluna, como o glUniformMatrix3fv
 * quer), a mesma do config/fliperos-color.c: as do filtro do CSS
 * (saturate, hue-rotate), que mantem a luminancia. */
static float matrix[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1};
static int matrix_on;

static void read_matrix(void)
{
    char value[32];
    int sat = 100, hue = 0, sw = 0;
    const char *file = getenv("FLIPEROS_COLOR_FILE");
    if (file) {
        FILE *f = fopen(file, "r");
        char line[128];
        while (f && fgets(line, sizeof(line), f)) {
            sscanf(line, "color_saturation=%d", &sat);
            sscanf(line, "color_hue=%d", &hue);
        }
        if (f)
            fclose(f);
        sw = 1;
    } else {
        if (conf_value("color_ctm", value, sizeof(value)))
            sw = !strcmp(value, "sw");
        if (conf_value("color_saturation", value, sizeof(value)))
            sat = atoi(value);
        if (conf_value("color_hue", value, sizeof(value)))
            hue = atoi(value);
    }
    sat = sat < 0 ? 0 : sat > 200 ? 200 : sat;
    hue = hue < -180 ? -180 : hue > 180 ? 180 : hue;
    matrix_on = sw && (sat != 100 || hue != 0);
    const double lr = 0.213, lg = 0.715, lb = 0.072;
    double s = sat / 100.0, a = hue * M_PI / 180.0, cs = cos(a), sn = sin(a);
    double st[9] = {lr + (1 - lr) * s, lg - lg * s, lb - lb * s,
                    lr - lr * s, lg + (1 - lg) * s, lb - lb * s,
                    lr - lr * s, lg - lg * s, lb + (1 - lb) * s};
    double hu[9] = {lr + cs * (1 - lr) - sn * lr, lg - cs * lg - sn * lg, lb - cs * lb + sn * (1 - lb),
                    lr - cs * lr + sn * 0.143, lg + cs * (1 - lg) + sn * 0.140, lb - cs * lb - sn * 0.283,
                    lr - cs * lr - sn * (1 - lr), lg - cs * lg + sn * lg, lb + cs * (1 - lb) + sn * lb};
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++) {
            double v = 0;
            for (int k = 0; k < 3; k++)
                v += hu[i * 3 + k] * st[k * 3 + j];
            matrix[j * 3 + i] = (float)v;
        }
}

/* As scanlines (ver o comeco): ligadas, o escuro (0 a 1), a parte escura de
 * cada linha do jogo (%), as linhas da tela por linha do jogo (0 = pela altura)
 * e o brilho que compensa. */
static int scan_on, scan_thickness = 50, scan_height;
static float scan_strength = 0.5f, scan_boost = 1.15f;

static int scan_int(const char *lines, const char *key, int def, int lo, int hi)
{
    char value[32];
    int v = def;
    if (lines_value(lines, key, value, sizeof(value)))
        v = atoi(value);
    return v < lo ? lo : v > hi ? hi : v;
}

static void read_scanlines(void)
{
    char file_lines[1024] = "", value[32];
    const char *lines = conf_lines, *file = getenv("FLIPEROS_SCANLINES_FILE");
    if (file) {
        FILE *f = fopen(file, "r");
        size_t n = f ? fread(file_lines, 1, sizeof(file_lines) - 1, f) : 0;
        file_lines[n] = 0;
        if (f)
            fclose(f);
        lines = file_lines;
        scan_on = !(lines_value(lines, "scanlines", value, sizeof(value)) && !strcmp(value, "off"));
    } else {
        scan_on = conf_value("scanlines", value, sizeof(value)) && !strcmp(value, "on") &&
                  conf_value("frequency", value, sizeof(value)) && !strcmp(value, "31k");
    }
    scan_strength = scan_int(lines, "scanlines_strength", 50, 0, 100) / 100.0f;
    scan_thickness = scan_int(lines, "scanlines_thickness", 50, 10, 90);
    scan_height = scan_int(lines, "scanlines_height", 0, 0, 8);
    scan_boost = scan_int(lines, "scanlines_brightness", 115, 100, 200) / 100.0f;
    if (scan_strength <= 0.0f)
        scan_on = 0;
}

/* O filtro da tela (ver o comeco): o .slangp, so com monitor=lcd. A linha
 * inteira (o caminho pode ter espaco). */
static char shader_path[512];

static int line_rest(const char *lines, const char *key, char *out, size_t size)
{
    size_t k = strlen(key);
    int found = 0;
    for (const char *p = lines; *p;) {
        const char *end = strchr(p, '\n');
        size_t n = end ? (size_t)(end - p) : strlen(p);
        if (n > k && !strncmp(p, key, k) && p[k] == '=') {
            n -= k + 1;
            if (n >= size)
                n = size - 1;
            memcpy(out, p + k + 1, n);
            out[n] = 0;
            found = 1;
        }
        p = end ? end + 1 : p + strlen(p);
    }
    return found;
}

static void read_shader(void)
{
    char value[32], file_lines[1024] = "";
    const char *file = getenv("FLIPEROS_SHADER_FILE");
    shader_path[0] = 0;
    if (file) {
        FILE *f = fopen(file, "r");
        size_t n = f ? fread(file_lines, 1, sizeof(file_lines) - 1, f) : 0;
        file_lines[n] = 0;
        if (f)
            fclose(f);
        line_rest(file_lines, "shader_preset", shader_path, sizeof(shader_path));
        return;
    }
    if (conf_value("monitor", value, sizeof(value)) && !strcmp(value, "lcd"))
        line_rest(conf_lines, "shader_preset", shader_path, sizeof(shader_path));
}

/* scan_rows ALTURA: as linhas da tela por linha do jogo em rows (0 = sem
 * scanlines nesta altura) e quantas delas, as de baixo, escurecem em dark. */
static void scan_rows(int h, float *rows, float *dark)
{
    int n = scan_height ? scan_height : (int)(h / 224.0 + 0.1), d;
    if (n < 2) {
        *rows = 0.0f, *dark = 0.0f;
        return;
    }
    d = (int)(n * scan_thickness / 100.0 + 0.5);
    d = d < 1 ? 1 : d > n - 1 ? n - 1 : d;
    *rows = (float)n, *dark = (float)d;
}

/* interlaced: o modo ativo de alguma saida e entrelacado? Pergunta ao DRM
 * a cada 30 quadros (o RetroArch troca de modo no meio do jogo). Ler os
 * modos nao precisa ser o dono da tela. Todas as placas (card0 a card7): a
 * do monitor nem sempre e a card0 (o simpledrm do boot, um iGPU ao lado
 * da placa de video). FLIPEROS_DRM_CARD: so aquela. */
#define CARDS 8
static int fds[CARDS], fds_opened;

static void drm_open(void)
{
    if (fds_opened)
        return;
    const char *card = getenv("FLIPEROS_DRM_CARD");
    char path[32];
    for (int n = 0; n < CARDS; n++) {
        snprintf(path, sizeof(path), "/dev/dri/card%d", n);
        fds[n] = card && n ? -1 : open(card ? card : path, O_RDWR | O_CLOEXEC);
    }
    fds_opened = 1;
}

/* screen_hz: a taxa do modo ativo da tela (Hz; num entrelacado, a dos
 * campos), o 6o campo da linha do FPS: o config/fliperos-playlog compara o
 * FPS com ela (o jogo roda na velocidade certa?). A primeira saida com modo;
 * 0 sem nenhuma. Chamada uma vez por segundo (fps_tick). */
static double screen_hz(void)
{
    double hz = 0.0;
    drm_open();
    for (int n = 0; n < CARDS && hz <= 0.0; n++) {
        drmModeResPtr res = fds[n] < 0 ? NULL : drmModeGetResources(fds[n]);
        for (int i = 0; res && i < res->count_crtcs && hz <= 0.0; i++) {
            drmModeCrtcPtr crtc = drmModeGetCrtc(fds[n], res->crtcs[i]);
            if (crtc && crtc->mode_valid && crtc->mode.htotal && crtc->mode.vtotal) {
                hz = crtc->mode.clock * 1000.0 / ((double)crtc->mode.htotal * crtc->mode.vtotal);
                if (crtc->mode.flags & DRM_MODE_FLAG_INTERLACE)
                    hz *= 2.0;
                if (crtc->mode.flags & DRM_MODE_FLAG_DBLSCAN)
                    hz /= 2.0;
            }
            drmModeFreeCrtc(crtc);
        }
        drmModeFreeResources(res);
    }
    return hz;
}

static int interlaced(void)
{
    static int frames, state;
    if (forced)
        return 1;
    if (frames++ % 30)
        return state;
    drm_open();
    state = 0;
    for (int n = 0; n < CARDS && !state; n++) {
        drmModeResPtr res = fds[n] < 0 ? NULL : drmModeGetResources(fds[n]);
        for (int i = 0; res && i < res->count_crtcs && !state; i++) {
            drmModeCrtcPtr crtc = drmModeGetCrtc(fds[n], res->crtcs[i]);
            if (crtc && crtc->mode_valid && (crtc->mode.flags & DRM_MODE_FLAG_INTERLACE))
                state = 1;
            drmModeFreeCrtc(crtc);
        }
        drmModeFreeResources(res);
    }
    return state;
}

/* ── A imagem da OSD ────────────────────────────────────────────── */

/* O arquivo do config/fliperos-osd: o cabecalho e os pixels RGBA de cima para
 * baixo. seq impar: o desenho esta sendo gravado. */
#define OSD_MAGIC 0x44534f46u /* "FOSD" */
#define OSD_W 320
#define OSD_H 240
struct osd_file {
    uint32_t magic, seq, visible, width, height;
    unsigned char pixels[];
};
static const volatile struct osd_file *osd_map;
static size_t osd_size;
static ino_t osd_ino;
static int osd_refused;

/* osd_refuse: nao da para desenhar neste programa. O arquivo avisa o
 * fliperos-osd, que entao solta os controles em vez de deixar um menu invisivel
 * com eles presos. */
static void osd_refuse(void)
{
    const char *dir = getenv("XDG_RUNTIME_DIR");
    char path[300];
    osd_refused = 1;
    if (!dir || !*dir)
        return;
    snprintf(path, sizeof(path), "%s/fliperos-osd-refused", dir);
    FILE *f = fopen(path, "w");
    if (f) {
        fprintf(f, "%d\n", (int)getpid());
        fclose(f);
    }
}

/* osd_visible: a OSD esta aberta? O arquivo e procurado a cada quadro (um stat):
 * um programa que so troca o quadro quando a imagem muda (o fliperos-osd-x11 o faz
 * redesenhar quando a OSD muda) a mostra no primeiro quadro depois de ela abrir, e
 * nao 15 quadros (segundos) depois. Com ele aberto, o aviso de fechar vale no
 * quadro seguinte. */
static int osd_visible(void)
{
    const char *env = getenv("FLIPEROS_OSD_FILE");
    struct stat st;
    int have = !stat(env && *env ? env : "/run/fliperos-osd/screen", &st);
    if (osd_map && (!have || st.st_ino != osd_ino || !osd_map->visible)) {
        munmap((void *)osd_map, osd_size);
        osd_map = NULL;
    }
    if (!osd_map && have && st.st_size >= (off_t)(sizeof(struct osd_file) + OSD_W * OSD_H * 4)) {
        int fd = open(env && *env ? env : "/run/fliperos-osd/screen", O_RDONLY | O_CLOEXEC);
        void *map = fd < 0 ? MAP_FAILED : mmap(NULL, (size_t)st.st_size, PROT_READ, MAP_SHARED, fd, 0);
        if (fd >= 0)
            close(fd);
        if (map != MAP_FAILED) {
            const struct osd_file *f = map;
            if (f->magic == OSD_MAGIC && f->width == OSD_W && f->height == OSD_H) {
                osd_map = map;
                osd_size = (size_t)st.st_size;
                osd_ino = st.st_ino;
            } else {
                munmap(map, (size_t)st.st_size);
            }
        }
    }
    return osd_map && osd_map->visible;
}

/* ── O flash da pistola de luz (ver o comeco) ──────────────────────── */

#define GUN_MAX 4
#define GUN_FLASH_FRAMES 2
static int gun_fd[GUN_MAX], gun_count;
static int gun_mode = 1; /* 0 desligado, 1 pulse, 2 hold */
static float gun_level = 1.0f;
static int gun_frames, gun_held;

static void read_gun_flash(void)
{
    char value[32];
    gun_mode = 1;
    if (conf_value("gun_flash", value, sizeof(value)))
        gun_mode = !strcmp(value, "off") ? 0 : !strcmp(value, "hold") ? 2 : 1;
    int level = conf_value("gun_flash_level", value, sizeof(value)) ? atoi(value) : 100;
    gun_level = (level < 10 ? 10 : level > 100 ? 100 : level) / 100.0f;
}

/* gun_tagged N: o /dev/input/eventN e uma pistola (ID_INPUT_GUN no udev). */
static int gun_tagged(int n)
{
    char path[64], line[128];
    int gun = 0;
    snprintf(path, sizeof(path), "/run/udev/data/c13:%d", 64 + n);
    FILE *f = fopen(path, "r");
    while (f && !gun && fgets(line, sizeof(line), f))
        gun = !strncmp(line, "E:ID_INPUT_GUN=1", 16);
    if (f)
        fclose(f);
    return gun;
}

static void gun_open(const char *path)
{
    int fd = gun_count < GUN_MAX ? open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC) : -1;
    if (fd >= 0)
        gun_fd[gun_count++] = fd;
}

static void gun_scan(void)
{
    char path[64];
    const char *env = getenv("FLIPEROS_GUN_DEVICES");
    while (gun_count > 0)
        close(gun_fd[--gun_count]);
    if (env && *env) {
        char list[512], *save = NULL;
        snprintf(list, sizeof(list), "%s", env);
        for (char *p = strtok_r(list, ":", &save); p; p = strtok_r(NULL, ":", &save))
            gun_open(p);
        return;
    }
    for (int n = 0; n < 32 && gun_count < GUN_MAX; n++) {
        if (gun_tagged(n)) {
            snprintf(path, sizeof(path), "/dev/input/event%d", n);
            gun_open(path);
        }
    }
}

/* gun_flash: o brilho do flash neste quadro (0: sem flash). Sem pistola
 * aberta, procura uma a cada 120 quadros; a que sai (ENODEV) e procurada de
 * novo. O gatilho e o MSC_RAW do driver do GunCon 2, que vem na hora: o
 * BTN_LEFT dele espera o flash quando a pistola nao ve luz (flash_ms), e o
 * flash por ele so vinha depois da espera. O BTN_LEFT vale para as outras
 * pistolas. */
static float gun_flash(void)
{
    static int frames;
    struct input_event ev;
    if (!gun_mode)
        return 0.0f;
    if (gun_count <= 0 && !(frames++ % 120))
        gun_scan();
    for (int i = 0; i < gun_count; i++) {
        ssize_t n;
        while ((n = read(gun_fd[i], &ev, sizeof(ev))) == (ssize_t)sizeof(ev)) {
            int trigger = (ev.type == EV_KEY && ev.code == BTN_LEFT) || (ev.type == EV_MSC && ev.code == MSC_RAW);
            if (trigger && ev.value == 1)
                gun_held = 1, gun_frames = GUN_FLASH_FRAMES;
            else if (trigger && ev.value == 0)
                gun_held = 0;
        }
        if (n < 0 && errno == ENODEV) {
            while (gun_count > 0)
                close(gun_fd[--gun_count]);
            gun_held = 0;
            break;
        }
    }
    if (gun_mode == 2 && gun_held)
        return gun_level;
    if (gun_frames > 0) {
        gun_frames--;
        return gun_level;
    }
    return 0.0f;
}

/* ── O filtro (OpenGL) ──────────────────────────────────────────── */

typedef void *(*getproc_fn)(const char *);

/* Os ponteiros com o tipo do proprio prototipo (GL_GLEXT_PROTOTYPES): o
 * glext.h nao tem os tipos PFN das funcoes do OpenGL 1.x. Nada e ligado na
 * libGL: cada funcao vem do GetProcAddress do contexto do programa. */
#define F(name) __typeof__(&gl##name) name;
static struct {
    F(GetIntegerv) F(GetString) F(IsEnabled) F(Enable) F(Disable) F(Viewport) F(ColorMask) F(GetBooleanv)
    F(ActiveTexture) F(BindTexture) F(GenTextures) F(TexImage2D) F(TexParameteri) F(CopyTexSubImage2D)
    F(BindFramebuffer) F(ReadBuffer) F(DrawBuffer) F(UseProgram) F(CreateShader) F(ShaderSource)
    F(CompileShader) F(GetShaderiv) F(CreateProgram) F(AttachShader) F(LinkProgram) F(GetProgramiv)
    F(GetUniformLocation) F(Uniform1i) F(Uniform3f) F(GenVertexArrays) F(BindVertexArray) F(BindSampler)
    F(DrawArrays) F(UniformMatrix3fv) F(ReadPixels) F(PixelStorei) F(BindBuffer)
    F(TexSubImage2D) F(BlendFuncSeparate) F(BlendEquationSeparate) F(Uniform2f)
    F(ClearColor) F(Clear) F(GetFloatv)
    F(GenFramebuffers) F(FramebufferTexture2D) F(BlitFramebuffer) F(CheckFramebufferStatus)
} gl;
#undef F

/* Os recursos de cada contexto do programa (quase sempre um). */
#define CONTEXTS 8
static struct ctx {
    void *id;
    int broken;
    GLuint prog, tex, vao;
    GLint u_tex, u_w, u_m, u_s;
    int tw, th;
    int gles, core;
    int tw_logged;
    GLuint osd_prog, osd_tex;
    GLint osd_u_tex, osd_u_size;
    uint32_t osd_seq;
    /* O filtro da tela: a cadeia do preset (chain_path), a imagem reduzida
     * (src, sw x sh) e a saida do tamanho do quadro (out, ow x oh). */
    void *chain;
    char chain_path[512];
    int shader_broken, sw, sh, ow, oh;
    GLuint src_tex, src_fbo, out_tex, out_fbo;
    size_t frames;
} ctxs[CONTEXTS];

/* ── O librashader (o filtro da tela) ───────────────────────────── */
/* Os tipos e as funcoes da C API 5, ABI 2 (librashader 0.12, include/
 * librashader.h, licenca MIT, Copyright 2022 chyyran), so o que o OpenGL usa. */
typedef struct _libra_error *libra_error_t;
typedef struct _shader_preset *libra_shader_preset_t;
typedef struct _filter_chain_gl *libra_gl_filter_chain_t;
typedef const void *(*libra_gl_loader_t)(const char *);
typedef struct {
    size_t version;
    uint16_t glsl_version;
    _Bool use_dsa, force_no_mipmaps, disable_cache;
} libra_gl_opt;
typedef struct {
    uint32_t handle, format, width, height;
} libra_image_gl;
typedef struct {
    float x, y;
    uint32_t width, height;
} libra_viewport;
typedef struct {
    size_t version;
    _Bool clear_history;
    int32_t frame_direction;
    uint32_t rotation, total_subframes, current_subframe;
    float aspect_ratio, frames_per_second;
    uint32_t frametime_delta, color_space;
    float brightness_nits;
    uint32_t expand_gamut;
    float gyroscope[3], accelerometer[3], accelerometer_rest[3];
} libra_frame_opt;
#define LIBRA_API 5
#define LIBRA_ABI 2

static struct {
    int state; /* 0 = nao tentou, 1 = pronta, -1 = sem ela */
    size_t (*abi)(void);
    libra_error_t (*preset_create)(const char *, libra_shader_preset_t *);
    libra_error_t (*preset_free)(libra_shader_preset_t *);
    libra_error_t (*chain_create)(libra_shader_preset_t *, libra_gl_loader_t, const libra_gl_opt *,
                                  libra_gl_filter_chain_t *);
    libra_error_t (*chain_frame)(libra_gl_filter_chain_t *, size_t, libra_image_gl, libra_image_gl,
                                 const libra_viewport *, const float *, const libra_frame_opt *);
    libra_error_t (*chain_free)(libra_gl_filter_chain_t *);
    int32_t (*error_write)(libra_error_t, char **);
    int32_t (*error_free_string)(char **);
    int32_t (*error_free)(libra_error_t *);
} libra;

static int libra_load(void)
{
    if (libra.state)
        return libra.state > 0;
    const char *path = getenv("FLIPEROS_SHADER_LIB");
    void *h = dlopen(path && *path ? path : "/usr/local/lib/fliperos/librashader.so", RTLD_NOW | RTLD_LOCAL);
    libra.state = -1;
    if (!h) {
        log_once("the screen filter is not installed (librashader); no filter");
        return 0;
    }
#define S(field, name) (*(void **)&libra.field = real_dlsym()(h, name))
    S(abi, "libra_instance_abi_version");
    S(preset_create, "libra_preset_create");
    S(preset_free, "libra_preset_free");
    S(chain_create, "libra_gl_filter_chain_create");
    S(chain_frame, "libra_gl_filter_chain_frame");
    S(chain_free, "libra_gl_filter_chain_free");
    S(error_write, "libra_error_write");
    S(error_free_string, "libra_error_free_string");
    S(error_free, "libra_error_free");
#undef S
    if (!libra.abi || libra.abi() != LIBRA_ABI || !libra.preset_create || !libra.preset_free ||
        !libra.chain_create || !libra.chain_frame || !libra.chain_free) {
        log_once("librashader is not the expected version; no screen filter");
        return 0;
    }
    libra.state = 1;
    return 1;
}

/* libra_fail: o erro do librashader no log, e solto. */
static void libra_fail(const char *what, libra_error_t err)
{
    char *msg = NULL;
    if (!getenv("FLIPEROS_DEFLICKER_QUIET")) {
        if (err && libra.error_write && !libra.error_write(err, &msg) && msg)
            fprintf(stderr, "fliperos-deflicker: screen filter: %s: %s\n", what, msg);
        else
            fprintf(stderr, "fliperos-deflicker: screen filter: %s\n", what);
    }
    if (msg && libra.error_free_string)
        libra.error_free_string(&msg);
    if (err && libra.error_free)
        libra.error_free(&err);
}

static int load_gl(getproc_fn get)
{
#define L(name) (gl.name = (void *)get("gl" #name))
    L(GetIntegerv); L(GetString); L(IsEnabled); L(Enable); L(Disable); L(Viewport); L(ColorMask);
    L(GetBooleanv); L(ActiveTexture); L(BindTexture); L(GenTextures); L(TexImage2D); L(TexParameteri);
    L(CopyTexSubImage2D); L(BindFramebuffer); L(ReadBuffer); L(DrawBuffer); L(UseProgram);
    L(CreateShader); L(ShaderSource); L(CompileShader); L(GetShaderiv); L(CreateProgram);
    L(AttachShader); L(LinkProgram); L(GetProgramiv); L(GetUniformLocation); L(Uniform1i);
    L(Uniform3f); L(GenVertexArrays); L(BindVertexArray); L(BindSampler); L(DrawArrays); L(UniformMatrix3fv);
    L(ReadPixels); L(PixelStorei); L(BindBuffer);
    L(TexSubImage2D); L(BlendFuncSeparate); L(BlendEquationSeparate); L(Uniform2f);
    L(ClearColor); L(Clear); L(GetFloatv);
    L(GenFramebuffers); L(FramebufferTexture2D); L(BlitFramebuffer); L(CheckFramebufferStatus);
#undef L
    return gl.GetIntegerv && gl.GetString && gl.CopyTexSubImage2D && gl.CreateShader && gl.DrawArrays &&
           gl.BindFramebuffer && gl.UseProgram && gl.Uniform3f && gl.UniformMatrix3fv;
}

/* As tres linhas: a de cima (y+1 no OpenGL, que conta de baixo), a propria
 * e a de baixo, pelos pesos. As scanlines (s: o escuro, as linhas da tela por
 * linha do jogo, as escuras), contando as linhas de cima para baixo. */
static const char *frag_body =
    "void main() {\n"
    "    ivec2 p = ivec2(gl_FragCoord.xy);\n"
    "    int top = textureSize(tex, 0).y - 1;\n"
    "    vec4 up = texelFetch(tex, ivec2(p.x, min(p.y + 1, top)), 0);\n"
    "    vec4 mid = texelFetch(tex, p, 0);\n"
    "    vec4 down = texelFetch(tex, ivec2(p.x, max(p.y - 1, 0)), 0);\n"
    "    vec4 c = up * w.x + mid * w.y + down * w.z;\n"
    "    if (s.y > 1.5 && mod(float(top - p.y), s.y) >= s.y - s.z - 0.5)\n"
    "        c.rgb *= 1.0 - s.x;\n"
    "    OUT = vec4(clamp(m * c.rgb, 0.0, 1.0), c.a);\n"
    "}\n";

/* A OSD: a imagem de 320x240 esticada no quadro (cada pixel dela vira 2x1 em
 * 640x240, 2x2 em 640x480), com a transparencia. O OpenGL conta de baixo. */
static const char *osd_frag_body =
    "void main() {\n"
    "    OUT = texture(tex, vec2(gl_FragCoord.x / size.x, 1.0 - gl_FragCoord.y / size.y));\n"
    "}\n";

static const char *vert_body =
    "void main() {\n"
    "    vec2 p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);\n"
    "    gl_Position = vec4(p, 0.0, 1.0);\n"
    "}\n";

static GLuint shader(GLenum type, const char *head, const char *body)
{
    const char *src[2] = {head, body};
    GLuint s = gl.CreateShader(type);
    GLint ok = 0;
    gl.ShaderSource(s, 2, src, NULL);
    gl.CompileShader(s);
    gl.GetShaderiv(s, GL_COMPILE_STATUS, &ok);
    return ok ? s : 0;
}

static int setup(struct ctx *c)
{
    const char *version = (const char *)gl.GetString(GL_VERSION);
    const char *vhead, *fhead;
    GLint profile = 0, major = 0;
    c->gles = version && strstr(version, "OpenGL ES") != NULL;
    gl.GetIntegerv(GL_MAJOR_VERSION, &major);
    if (!c->gles && major >= 3) {
        gl.GetIntegerv(GL_CONTEXT_PROFILE_MASK, &profile);
        c->core = (profile & GL_CONTEXT_CORE_PROFILE_BIT) != 0;
    }
    if (major < 3) {
        log_once("OpenGL 3.0 or newer is needed; filter off for this program");
        return 0;
    }
    if (c->gles) {
        vhead = "#version 300 es\n";
        fhead = "#version 300 es\nprecision highp float;\nuniform highp sampler2D tex;\nuniform vec3 w;\n"
                "uniform mat3 m;\nuniform vec3 s;\nout vec4 color;\n#define OUT color\n";
    } else if (c->core) {
        vhead = "#version 150\n";
        fhead = "#version 150\nuniform sampler2D tex;\nuniform vec3 w;\nuniform mat3 m;\nuniform vec3 s;\n"
                "out vec4 color;\n#define OUT color\n";
    } else {
        vhead = "#version 130\n";
        fhead = "#version 130\nuniform sampler2D tex;\nuniform vec3 w;\nuniform mat3 m;\nuniform vec3 s;\n"
                "#define OUT gl_FragColor\n";
    }
    GLuint vs = shader(GL_VERTEX_SHADER, vhead, vert_body);
    GLuint fs = shader(GL_FRAGMENT_SHADER, fhead, frag_body);
    GLint ok = 0;
    if (!vs || !fs) {
        log_once("the filter shader did not compile; filter off for this program");
        return 0;
    }
    c->prog = gl.CreateProgram();
    gl.AttachShader(c->prog, vs);
    gl.AttachShader(c->prog, fs);
    gl.LinkProgram(c->prog);
    gl.GetProgramiv(c->prog, GL_LINK_STATUS, &ok);
    if (!ok) {
        log_once("the filter shader did not link; filter off for this program");
        return 0;
    }
    c->u_tex = gl.GetUniformLocation(c->prog, "tex");
    c->u_w = gl.GetUniformLocation(c->prog, "w");
    c->u_m = gl.GetUniformLocation(c->prog, "m");
    c->u_s = gl.GetUniformLocation(c->prog, "s");
    gl.GenTextures(1, &c->tex);
    if (gl.GenVertexArrays)
        gl.GenVertexArrays(1, &c->vao);
    return 1;
}

/* osd_setup: o programa e a textura da OSD neste contexto. */
static int osd_setup(struct ctx *c)
{
    const char *vhead, *fhead;
    GLint ok = 0;
    if (c->gles) {
        vhead = "#version 300 es\n";
        fhead = "#version 300 es\nprecision highp float;\nuniform highp sampler2D tex;\nuniform vec2 size;\n"
                "out vec4 color;\n#define OUT color\n";
    } else if (c->core) {
        vhead = "#version 150\n";
        fhead = "#version 150\nuniform sampler2D tex;\nuniform vec2 size;\nout vec4 color;\n#define OUT color\n";
    } else {
        vhead = "#version 130\n";
        fhead = "#version 130\nuniform sampler2D tex;\nuniform vec2 size;\n#define OUT gl_FragColor\n";
    }
    if (!gl.TexSubImage2D || !gl.BlendFuncSeparate || !gl.BlendEquationSeparate || !gl.Uniform2f)
        return 0;
    GLuint vs = shader(GL_VERTEX_SHADER, vhead, vert_body), fs = shader(GL_FRAGMENT_SHADER, fhead, osd_frag_body);
    if (!vs || !fs)
        return 0;
    c->osd_prog = gl.CreateProgram();
    gl.AttachShader(c->osd_prog, vs);
    gl.AttachShader(c->osd_prog, fs);
    gl.LinkProgram(c->osd_prog);
    gl.GetProgramiv(c->osd_prog, GL_LINK_STATUS, &ok);
    if (!ok)
        return 0;
    c->osd_u_tex = gl.GetUniformLocation(c->osd_prog, "tex");
    c->osd_u_size = gl.GetUniformLocation(c->osd_prog, "size");
    /* A textura fica ligada na unidade 0 (filter() guardou a do programa). */
    gl.GenTextures(1, &c->osd_tex);
    gl.BindTexture(GL_TEXTURE_2D, c->osd_tex);
    gl.TexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, OSD_W, OSD_H, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 0);
    return 1;
}

/* osd_draw: a OSD por cima do back buffer (ligado e sem os testes, ver filter). */
static void osd_draw(struct ctx *c, int w, int h)
{
    if (osd_refused)
        return;
    if (!c->osd_prog && !osd_setup(c)) {
        log_once("could not prepare the on-screen menu in this program");
        osd_refuse();
        return;
    }
    gl.BindTexture(GL_TEXTURE_2D, c->osd_tex);
    uint32_t seq = osd_map->seq;
    if (!(seq & 1) && seq != c->osd_seq) {
        /* O estado de leitura de pixels do programa nao vale aqui. */
        GLint pbo = 0, align = 4, row = 0, skip_rows = 0, skip_pixels = 0;
        if (gl.BindBuffer) {
            gl.GetIntegerv(GL_PIXEL_UNPACK_BUFFER_BINDING, &pbo);
            if (pbo)
                gl.BindBuffer(GL_PIXEL_UNPACK_BUFFER, 0);
        }
        gl.GetIntegerv(GL_UNPACK_ALIGNMENT, &align);
        gl.GetIntegerv(GL_UNPACK_ROW_LENGTH, &row);
        gl.GetIntegerv(GL_UNPACK_SKIP_ROWS, &skip_rows);
        gl.GetIntegerv(GL_UNPACK_SKIP_PIXELS, &skip_pixels);
        gl.PixelStorei(GL_UNPACK_ALIGNMENT, 4);
        gl.PixelStorei(GL_UNPACK_ROW_LENGTH, 0);
        gl.PixelStorei(GL_UNPACK_SKIP_ROWS, 0);
        gl.PixelStorei(GL_UNPACK_SKIP_PIXELS, 0);
        gl.TexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, OSD_W, OSD_H, GL_RGBA, GL_UNSIGNED_BYTE, (const void *)osd_map->pixels);
        gl.PixelStorei(GL_UNPACK_ALIGNMENT, align);
        gl.PixelStorei(GL_UNPACK_ROW_LENGTH, row);
        gl.PixelStorei(GL_UNPACK_SKIP_ROWS, skip_rows);
        gl.PixelStorei(GL_UNPACK_SKIP_PIXELS, skip_pixels);
        if (gl.BindBuffer && pbo)
            gl.BindBuffer(GL_PIXEL_UNPACK_BUFFER, (GLuint)pbo);
        /* Se ele regravou durante a copia, copia de novo no proximo quadro. */
        if (osd_map->seq == seq)
            c->osd_seq = seq;
    }
    GLint src_rgb, dst_rgb, src_a, dst_a, eq_rgb, eq_a;
    gl.GetIntegerv(GL_BLEND_SRC_RGB, &src_rgb);
    gl.GetIntegerv(GL_BLEND_DST_RGB, &dst_rgb);
    gl.GetIntegerv(GL_BLEND_SRC_ALPHA, &src_a);
    gl.GetIntegerv(GL_BLEND_DST_ALPHA, &dst_a);
    gl.GetIntegerv(GL_BLEND_EQUATION_RGB, &eq_rgb);
    gl.GetIntegerv(GL_BLEND_EQUATION_ALPHA, &eq_a);
    gl.Enable(GL_BLEND);
    gl.BlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE);
    gl.BlendEquationSeparate(GL_FUNC_ADD, GL_FUNC_ADD);
    gl.ColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
    gl.Viewport(0, 0, w, h);
    gl.UseProgram(c->osd_prog);
    gl.Uniform1i(c->osd_u_tex, 0);
    gl.Uniform2f(c->osd_u_size, (float)w, (float)h);
    if (gl.BindSampler)
        gl.BindSampler(0, 0);
    if (c->vao)
        gl.BindVertexArray(c->vao);
    gl.DrawArrays(GL_TRIANGLES, 0, 3);
    gl.BlendFuncSeparate((GLenum)src_rgb, (GLenum)dst_rgb, (GLenum)src_a, (GLenum)dst_a);
    gl.BlendEquationSeparate((GLenum)eq_rgb, (GLenum)eq_a);
    gl.Disable(GL_BLEND);
}

/* shader_target: uma textura RGBA8 de w x h presa num framebuffer. */
static int shader_target(GLuint *tex, GLuint *fbo, int w, int h)
{
    if (!*tex)
        gl.GenTextures(1, tex);
    if (!*fbo)
        gl.GenFramebuffers(1, fbo);
    gl.BindTexture(GL_TEXTURE_2D, *tex);
    gl.TexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 0);
    gl.BindFramebuffer(GL_FRAMEBUFFER, *fbo);
    gl.FramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, *tex, 0);
    return gl.CheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE;
}

/* shader_pass: o back buffer (w x h) reduzido na escala da interface, pelo
 * preset, e de volta no back buffer. 0 = nao deu (o quadro fica como estava). */
static int shader_pass(struct ctx *c, getproc_fn get, int w, int h)
{
    if (c->gles || c->shader_broken || !libra_load())
        return 0;
    if (!gl.GenFramebuffers || !gl.FramebufferTexture2D || !gl.BlitFramebuffer || !gl.CheckFramebufferStatus) {
        c->shader_broken = 1;
        return 0;
    }
    if (strcmp(c->chain_path, shader_path)) {
        libra_shader_preset_t preset = NULL;
        libra_gl_filter_chain_t chain = NULL;
        libra_error_t err;
        libra_gl_opt opt = {LIBRA_API, 330, 0, 0, 0};
        if (c->chain) {
            chain = c->chain;
            libra.chain_free(&chain);
            c->chain = NULL;
        }
        snprintf(c->chain_path, sizeof(c->chain_path), "%s", shader_path);
        c->frames = 0;
        if ((err = libra.preset_create(shader_path, &preset))) {
            libra_fail(shader_path, err);
            return 0;
        }
        chain = NULL;
        err = libra.chain_create(&preset, (libra_gl_loader_t)get, &opt, &chain);
        /* O chain_create consome o preset (e o zera); solto so se ficou. */
        if (preset)
            libra.preset_free(&preset);
        if (err) {
            libra_fail(shader_path, err);
            return 0;
        }
        c->chain = chain;
    }
    if (!c->chain)
        return 0;
    /* A mesma escala da interface (theme.set_screen): 1080 linhas dao 270. */
    int k = h / 240 > 1 ? h / 240 : 1, sw = w / k, sh = h / k;
    if ((c->sw != sw || c->sh != sh) && !shader_target(&c->src_tex, &c->src_fbo, sw, sh))
        return 0;
    c->sw = sw, c->sh = sh;
    if ((c->ow != w || c->oh != h) && !shader_target(&c->out_tex, &c->out_fbo, w, h))
        return 0;
    c->ow = w, c->oh = h;
    gl.BindFramebuffer(GL_READ_FRAMEBUFFER, 0);
    gl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, c->src_fbo);
    gl.BlitFramebuffer(0, 0, w, h, 0, 0, sw, sh, GL_COLOR_BUFFER_BIT, GL_NEAREST);
    libra_image_gl in = {c->src_tex, GL_RGBA8, (uint32_t)sw, (uint32_t)sh};
    libra_image_gl out = {c->out_tex, GL_RGBA8, (uint32_t)w, (uint32_t)h};
    libra_viewport vp = {0.0f, 0.0f, (uint32_t)w, (uint32_t)h};
    libra_frame_opt fo = {.version = LIBRA_API, .frame_direction = 1, .total_subframes = 1,
                          .current_subframe = 1, .frames_per_second = 60.0f, .brightness_nits = 200.0f};
    libra_gl_filter_chain_t chain = c->chain;
    libra_error_t err = libra.chain_frame(&chain, c->frames++, in, out, &vp, NULL, &fo);
    if (err) {
        libra_fail(c->chain_path, err);
        libra.chain_free(&chain);
        c->chain = NULL;
        return 0;
    }
    gl.BindFramebuffer(GL_READ_FRAMEBUFFER, c->out_fbo);
    gl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
    gl.BlitFramebuffer(0, 0, w, h, 0, 0, w, h, GL_COLOR_BUFFER_BIT, GL_NEAREST);
    return 1;
}

static struct ctx *context(void *id)
{
    struct ctx *free_slot = NULL;
    for (int i = 0; i < CONTEXTS; i++) {
        if (ctxs[i].id == id)
            return &ctxs[i];
        if (!ctxs[i].id && !free_slot)
            free_slot = &ctxs[i];
    }
    if (!free_slot)
        free_slot = &ctxs[0];
    memset(free_slot, 0, sizeof(*free_slot));
    free_slot->id = id;
    return free_slot;
}

/* filter: a imagem do quadro (o back buffer, LARGURA x ALTURA) ganha a OSD
 * (osd) e passa pelo filtro (pass, o que active() deu), no proprio back
 * buffer: as tres linhas com o modo entrelacado (deflick), so a propria linha
 * sem ele (a matriz de cor e as scanlines). A OSD antes do filtro: a letra dela
 * tambem nao treme. */
static int gl_ready(getproc_fn get)
{
    static int loaded = -1;
    if (loaded < 0)
        loaded = load_gl(get);
    return loaded;
}

static void filter(void *ctx_id, getproc_fn get, int w, int h, int pass, int deflick, int osd, float flash)
{
    struct ctx *c;
    if (!gl_ready(get) || !ctx_id || w <= 0 || h <= 0)
        return;
    c = context(ctx_id);
    if (c->broken) {
        if (osd && !osd_refused)
            osd_refuse();
        return;
    }
    if (!c->prog && !setup(c)) {
        c->broken = 1;
        return;
    }
    /* As scanlines nesta altura (num 240p nativo, nenhuma) e a matriz: a de
     * cor (ou nenhuma) vezes o brilho que compensa o escuro. */
    float rows = 0.0f, dark = 0.0f, m[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1};
    if (pass & 4)
        scan_rows(h, &rows, &dark);
    if (rows < 2.0f)
        pass &= ~4;
    if (pass & 2)
        memcpy(m, matrix, sizeof(m));
    for (int i = 0; (pass & 4) && i < 9; i++)
        m[i] *= scan_boost;
    if (!pass && !osd && flash <= 0.0f)
        return;

    /* O estado do programa, para devolver. */
    GLint prog, vao = 0, draw_fb, read_fb, active, tex, sampler = 0, viewport[4], read_buf = 0, draw_buf = 0;
    GLboolean mask[4];
    GLenum caps[] = {GL_BLEND, GL_DEPTH_TEST, GL_STENCIL_TEST, GL_SCISSOR_TEST, GL_CULL_FACE,
                     GL_FRAMEBUFFER_SRGB, GL_RASTERIZER_DISCARD};
    GLboolean on[sizeof(caps) / sizeof(caps[0])];
    int ncaps = c->gles ? 5 : (int)(sizeof(caps) / sizeof(caps[0]));
    gl.GetIntegerv(GL_CURRENT_PROGRAM, &prog);
    if (gl.BindVertexArray)
        gl.GetIntegerv(GL_VERTEX_ARRAY_BINDING, &vao);
    gl.GetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &draw_fb);
    gl.GetIntegerv(GL_READ_FRAMEBUFFER_BINDING, &read_fb);
    gl.GetIntegerv(GL_ACTIVE_TEXTURE, &active);
    gl.ActiveTexture(GL_TEXTURE0);
    gl.GetIntegerv(GL_TEXTURE_BINDING_2D, &tex);
    if (gl.BindSampler)
        gl.GetIntegerv(GL_SAMPLER_BINDING, &sampler);
    gl.GetIntegerv(GL_VIEWPORT, viewport);
    gl.GetBooleanv(GL_COLOR_WRITEMASK, mask);
    for (int i = 0; i < ncaps; i++)
        on[i] = gl.IsEnabled(caps[i]);
    /* O filtro da tela mexe em mais: as texturas e os samplers de varias
     * unidades, os buffers e o desempacotar dos pixels. */
    enum { UNITS = 16 };
    GLint unit_tex[UNITS], unit_sampler[UNITS], array_buf = 0, ubo = 0, unpack_buf = 0, unpack_align = 4;
    GLint unpack_row = 0;
    if (pass & 8) {
        for (int i = 0; i < UNITS; i++) {
            gl.ActiveTexture(GL_TEXTURE0 + i);
            gl.GetIntegerv(GL_TEXTURE_BINDING_2D, &unit_tex[i]);
            unit_sampler[i] = 0;
            if (gl.BindSampler)
                gl.GetIntegerv(GL_SAMPLER_BINDING, &unit_sampler[i]);
        }
        gl.ActiveTexture(GL_TEXTURE0);
        gl.GetIntegerv(GL_ARRAY_BUFFER_BINDING, &array_buf);
        gl.GetIntegerv(GL_UNIFORM_BUFFER_BINDING, &ubo);
        gl.GetIntegerv(GL_PIXEL_UNPACK_BUFFER_BINDING, &unpack_buf);
        gl.GetIntegerv(GL_UNPACK_ALIGNMENT, &unpack_align);
        gl.GetIntegerv(GL_UNPACK_ROW_LENGTH, &unpack_row);
    }

    gl.BindFramebuffer(GL_READ_FRAMEBUFFER, 0);
    gl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
    if (!c->gles) {
        gl.GetIntegerv(GL_READ_BUFFER, &read_buf);
        gl.GetIntegerv(GL_DRAW_BUFFER, &draw_buf);
        gl.ReadBuffer(GL_BACK);
        gl.DrawBuffer(GL_BACK);
    }

    for (int i = 0; i < ncaps; i++)
        gl.Disable(caps[i]);
    if (osd)
        osd_draw(c, w, h);

    if (pass & 7) {
        /* A imagem numa textura do tamanho do quadro. */
        gl.BindTexture(GL_TEXTURE_2D, c->tex);
        if (c->tw != w || c->th != h) {
            /* RGB: no OpenGL ES, um framebuffer sem alfa nao copia numa
             * textura com alfa. */
            gl.TexImage2D(GL_TEXTURE_2D, 0, GL_RGB8, w, h, 0, GL_RGB, GL_UNSIGNED_BYTE, NULL);
            gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
            gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
            gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 0);
            c->tw = w, c->th = h;
        }
        gl.CopyTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 0, 0, w, h);
        if (gl.BindSampler)
            gl.BindSampler(0, 0);

        gl.ColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
        gl.Viewport(0, 0, w, h);
        gl.UseProgram(c->prog);
        gl.Uniform1i(c->u_tex, 0);
        if (deflick)
            gl.Uniform3f(c->u_w, weights[0], weights[1], weights[2]);
        else
            gl.Uniform3f(c->u_w, 0.0f, 1.0f, 0.0f);
        gl.UniformMatrix3fv(c->u_m, 1, GL_FALSE, m);
        gl.Uniform3f(c->u_s, scan_strength, rows, dark);
        if (c->vao)
            gl.BindVertexArray(c->vao);
        gl.DrawArrays(GL_TRIANGLES, 0, 3);
        if (!c->tw_logged && getenv("FLIPEROS_DEFLICKER_DEBUG")) {
            fprintf(stderr, "fliperos-deflicker: filtering %dx%d (%s)\n", w, h,
                    c->gles ? "GLES" : c->core ? "core" : "compat");
            c->tw_logged = 1;
        }
    }

    if (pass & 8) {
        if (gl.BindBuffer)
            gl.BindBuffer(GL_PIXEL_UNPACK_BUFFER, 0);
        gl.PixelStorei(GL_UNPACK_ALIGNMENT, 4);
        gl.PixelStorei(GL_UNPACK_ROW_LENGTH, 0);
        shader_pass(c, get, w, h);
        gl.BindFramebuffer(GL_READ_FRAMEBUFFER, 0);
        gl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
        for (int i = UNITS - 1; i >= 0; i--) {
            gl.ActiveTexture(GL_TEXTURE0 + i);
            gl.BindTexture(GL_TEXTURE_2D, (GLuint)unit_tex[i]);
            if (gl.BindSampler)
                gl.BindSampler(i, (GLuint)unit_sampler[i]);
        }
        if (gl.BindBuffer) {
            gl.BindBuffer(GL_ARRAY_BUFFER, (GLuint)array_buf);
            gl.BindBuffer(GL_UNIFORM_BUFFER, (GLuint)ubo);
            gl.BindBuffer(GL_PIXEL_UNPACK_BUFFER, (GLuint)unpack_buf);
        }
        gl.PixelStorei(GL_UNPACK_ALIGNMENT, unpack_align);
        gl.PixelStorei(GL_UNPACK_ROW_LENGTH, unpack_row);
    }

    /* O flash da pistola por cima de tudo: o quadro inteiro claro. */
    if (flash > 0.0f && gl.ClearColor && gl.Clear && gl.GetFloatv) {
        GLfloat clear[4];
        gl.GetFloatv(GL_COLOR_CLEAR_VALUE, clear);
        gl.ColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
        gl.ClearColor(flash, flash, flash, 1.0f);
        gl.Clear(GL_COLOR_BUFFER_BIT);
        gl.ClearColor(clear[0], clear[1], clear[2], clear[3]);
    }

    /* De volta como estava. */
    if (gl.BindVertexArray)
        gl.BindVertexArray((GLuint)vao);
    gl.UseProgram((GLuint)prog);
    gl.BindTexture(GL_TEXTURE_2D, (GLuint)tex);
    if (gl.BindSampler)
        gl.BindSampler(0, (GLuint)sampler);
    gl.ActiveTexture((GLenum)active);
    gl.Viewport(viewport[0], viewport[1], viewport[2], viewport[3]);
    gl.ColorMask(mask[0], mask[1], mask[2], mask[3]);
    for (int i = 0; i < ncaps; i++)
        if (on[i])
            gl.Enable(caps[i]);
    if (!c->gles) {
        gl.ReadBuffer((GLenum)read_buf);
        gl.DrawBuffer((GLenum)draw_buf);
    }
    gl.BindFramebuffer(GL_READ_FRAMEBUFFER, (GLuint)read_fb);
    gl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, (GLuint)draw_fb);
}

/* active: o que fazer neste quadro: 1 = o filtro de flicker, 2 = a matriz
 * de cor, 4 = as scanlines, 8 = o filtro da tela (0 = nada). A cada 30 quadros confere se o core do
 * RetroArch mudou (o nivel pode ser outro) e rele os arquivos dos previews e
 * do calibrador, e o fliperos.conf quando ele muda. */
static int active(void)
{
    static int init, frames;
    if (!init) {
        const char *env = getenv("FLIPEROS_DEFLICKER_APP");
        snprintf(app, sizeof(app), "%s", env && *env ? env : program_invocation_short_name);
        load_conf();
        env = getenv("FLIPEROS_DEFLICKER_FORCE");
        forced = env && *env == '1';
        dl_iterate_phdr(find_core, core);
        read_level();
        read_matrix();
        read_scanlines();
        read_gun_flash();
        read_shader();
        init = 1;
    } else if (!(++frames % 30)) {
        char now[sizeof(core)] = "";
        dl_iterate_phdr(find_core, now);
        int changed = conf_changed();
        if (changed)
            load_conf();
        if (changed || strcmp(now, core) || getenv("FLIPEROS_DEFLICKER_FILE")) {
            memcpy(core, now, sizeof(core));
            read_level();
        }
        if (changed || getenv("FLIPEROS_COLOR_FILE"))
            read_matrix();
        if (changed || getenv("FLIPEROS_SCANLINES_FILE"))
            read_scanlines();
        if (changed)
            read_gun_flash();
        if (changed || getenv("FLIPEROS_SHADER_FILE"))
            read_shader();
    }
    return (!level_off && interlaced() ? 1 : 0) | (matrix_on ? 2 : 0) | (scan_on ? 4 : 0) | (shader_path[0] ? 8 : 0);
}

/* fps_tick: o FPS do programa para o painel web (config/fliperos-web): as
 * trocas de quadro de cada segundo, gravadas a cada segundo em
 * $XDG_RUNTIME_DIR/fliperos-fps (FLIPEROS_FPS_FILE troca o arquivo), numa
 * linha "pid fps programa core filtrando hz" (hz: screen_hz). Sem a pasta, nada. */
static void fps_tick(int what)
{
    static double start;
    static int count, disabled;
    static char path[256];
    struct timespec ts;
    if (disabled)
        return;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    double now = (double)ts.tv_sec + ts.tv_nsec / 1e9;
    if (!path[0]) {
        const char *file = getenv("FLIPEROS_FPS_FILE"), *dir = getenv("XDG_RUNTIME_DIR");
        if (file && *file)
            snprintf(path, sizeof(path), "%s", file);
        else if (dir && *dir)
            snprintf(path, sizeof(path), "%s/fliperos-fps", dir);
        else {
            disabled = 1;
            return;
        }
        start = now;
    }
    count++;
    if (now - start < 1.0)
        return;
    char tmp[300];
    snprintf(tmp, sizeof(tmp), "%s.%d", path, (int)getpid());
    FILE *f = fopen(tmp, "w");
    if (f) {
        fprintf(f, "%d %.1f %s %s %d %.3f\n", (int)getpid(), count / (now - start), app, core[0] ? core : "-", what & 1,
                screen_hz());
        fclose(f);
        if (rename(tmp, path))
            unlink(tmp);
    }
    count = 0;
    start = now;
}

/* O screenshot do painel web (config/fliperos-web): com o pedido
 * $XDG_RUNTIME_DIR/fliperos-shot-request (conferido a cada 15 quadros), o
 * quadro pronto, antes do filtro, vai para fliperos-shot.ppm na mesma pasta
 * e o pedido sai. */
static char shot_dir[256];

static int shot_wanted(void)
{
    static int frames, disabled;
    char request[300];
    if (disabled)
        return 0;
    if (!shot_dir[0]) {
        const char *dir = getenv("XDG_RUNTIME_DIR");
        if (!dir || !*dir) {
            disabled = 1;
            return 0;
        }
        snprintf(shot_dir, sizeof(shot_dir), "%s", dir);
    }
    if (frames++ % 15)
        return 0;
    snprintf(request, sizeof(request), "%s/fliperos-shot-request", shot_dir);
    return access(request, F_OK) == 0;
}

static void shot_take(getproc_fn get, int w, int h)
{
    char path[300], tmp[320];
    if (!gl_ready(get) || !gl.ReadPixels || !gl.PixelStorei || w <= 0 || h <= 0 || w > 16384 || h > 16384)
        return;
    unsigned char *pixels = malloc((size_t)w * h * 4);
    if (!pixels)
        return;
    GLint read_fb = 0, pack = 4, pbo = 0, read_buf = 0;
    const char *version = (const char *)gl.GetString(GL_VERSION);
    int gles = version && strstr(version, "OpenGL ES") != NULL;
    gl.GetIntegerv(GL_READ_FRAMEBUFFER_BINDING, &read_fb);
    gl.GetIntegerv(GL_PACK_ALIGNMENT, &pack);
    if (gl.BindBuffer)
        gl.GetIntegerv(GL_PIXEL_PACK_BUFFER_BINDING, &pbo);
    gl.BindFramebuffer(GL_READ_FRAMEBUFFER, 0);
    if (!gles) {
        gl.GetIntegerv(GL_READ_BUFFER, &read_buf);
        gl.ReadBuffer(GL_BACK);
    }
    if (gl.BindBuffer && pbo)
        gl.BindBuffer(GL_PIXEL_PACK_BUFFER, 0);
    gl.PixelStorei(GL_PACK_ALIGNMENT, 1);
    gl.ReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
    gl.PixelStorei(GL_PACK_ALIGNMENT, pack);
    if (gl.BindBuffer && pbo)
        gl.BindBuffer(GL_PIXEL_PACK_BUFFER, (GLuint)pbo);
    if (!gles)
        gl.ReadBuffer((GLenum)read_buf);
    gl.BindFramebuffer(GL_READ_FRAMEBUFFER, (GLuint)read_fb);
    /* PPM de cima para baixo (o OpenGL conta de baixo), sem o alfa. */
    snprintf(path, sizeof(path), "%s/fliperos-shot.ppm", shot_dir);
    snprintf(tmp, sizeof(tmp), "%s.%d", path, (int)getpid());
    FILE *f = fopen(tmp, "wb");
    if (f) {
        unsigned char *row = malloc((size_t)w * 3);
        fprintf(f, "P6\n%d %d\n255\n", w, h);
        for (int y = h - 1; row && y >= 0; y--) {
            const unsigned char *src = pixels + (size_t)y * w * 4;
            for (int x = 0; x < w; x++)
                memcpy(row + x * 3, src + x * 4, 3);
            fwrite(row, 3, (size_t)w, f);
        }
        free(row);
        fclose(f);
        if (rename(tmp, path))
            unlink(tmp);
    }
    free(pixels);
    snprintf(path, sizeof(path), "%s/fliperos-shot-request", shot_dir);
    unlink(path);
}

/* ── As trocas de quadro ────────────────────────────────────────── */

static void *glx_getproc(const char *name)
{
    static void *(*get)(const GLubyte *);
    if (!get)
        get = sym("glXGetProcAddressARB");
    return get ? get((const GLubyte *)name) : NULL;
}

static void *egl_getproc(const char *name)
{
    static void *(*get)(const char *);
    if (!get)
        get = sym("eglGetProcAddress");
    void *p = get ? get(name) : NULL;
    return p ? p : sym(name);
}

void glXSwapBuffers(Display *dpy, GLXDrawable drawable)
{
    static void (*real)(Display *, GLXDrawable);
    if (!real)
        real = sym("glXSwapBuffers");
    int what = active(), shot = shot_wanted(), osd = osd_visible();
    float flash = gun_flash();
    fps_tick(what);
    if (what || shot || osd || flash > 0.0f) {
        static GLXContext (*current)(void);
        static void (*query)(Display *, GLXDrawable, int, unsigned int *);
        unsigned int w = 0, h = 0;
        if (!current)
            current = sym("glXGetCurrentContext");
        if (!query)
            query = sym("glXQueryDrawable");
        if (current && query) {
            query(dpy, drawable, GLX_WIDTH, &w);
            query(dpy, drawable, GLX_HEIGHT, &h);
            if (shot)
                shot_take(glx_getproc, (int)w, (int)h);
            if (what || osd || flash > 0.0f)
                filter((void *)current(), glx_getproc, (int)w, (int)h, what, what & 1, osd, flash);
        }
    }
    if (real)
        real(dpy, drawable);
}

EGLBoolean eglSwapBuffers(EGLDisplay dpy, EGLSurface surface)
{
    static EGLBoolean (*real)(EGLDisplay, EGLSurface);
    if (!real)
        real = sym("eglSwapBuffers");
    int what = active(), shot = shot_wanted(), osd = osd_visible();
    float flash = gun_flash();
    fps_tick(what);
    if (what || shot || osd || flash > 0.0f) {
        static EGLContext (*current)(void);
        static EGLBoolean (*query)(EGLDisplay, EGLSurface, EGLint, EGLint *);
        EGLint w = 0, h = 0;
        if (!current)
            current = sym("eglGetCurrentContext");
        if (!query)
            query = sym("eglQuerySurface");
        if (current && query && query(dpy, surface, EGL_WIDTH, &w) && query(dpy, surface, EGL_HEIGHT, &h)) {
            if (shot)
                shot_take(egl_getproc, (int)w, (int)h);
            if (what || osd || flash > 0.0f)
                filter((void *)current(), egl_getproc, (int)w, (int)h, what, what & 1, osd, flash);
        }
    }
    return real ? real(dpy, surface) : EGL_FALSE;
}

/* Quem pede a troca de quadro pelo nome ganha a desta biblioteca. */
static void *hook(const char *name)
{
    if (!name)
        return NULL;
    if (!strcmp(name, "glXSwapBuffers"))
        return (void *)glXSwapBuffers;
    if (!strcmp(name, "eglSwapBuffers"))
        return (void *)eglSwapBuffers;
    return NULL;
}

__GLXextFuncPtr glXGetProcAddressARB(const GLubyte *name)
{
    static __GLXextFuncPtr (*real)(const GLubyte *);
    void *h = hook((const char *)name);
    if (h)
        return (__GLXextFuncPtr)h;
    if (!real)
        real = sym("glXGetProcAddressARB");
    return real ? real(name) : NULL;
}

__GLXextFuncPtr glXGetProcAddress(const GLubyte *name)
{
    return glXGetProcAddressARB(name);
}

__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name)
{
    static __eglMustCastToProperFunctionPointerType (*real)(const char *);
    void *h = hook(name);
    if (h)
        return (__eglMustCastToProperFunctionPointerType)h;
    if (!real)
        real = sym("eglGetProcAddress");
    return real ? real(name) : NULL;
}

void *dlsym(void *handle, const char *name)
{
    void *h = hook(name);
    if (h)
        return h;
    if (!strcmp(name, "glXGetProcAddressARB"))
        return (void *)glXGetProcAddressARB;
    if (!strcmp(name, "glXGetProcAddress"))
        return (void *)glXGetProcAddress;
    if (!strcmp(name, "eglGetProcAddress"))
        return (void *)eglGetProcAddress;
    return real_dlsym()(handle, name);
}
