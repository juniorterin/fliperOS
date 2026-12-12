// LD_PRELOAD do dmdserver do zedmd-emu: faz o pty do emulador passar por uma
// porta serial para a libserialport (a do ~/zedmd), sem tocar no resto.
//  - lstat/readlink de /sys/class/tty/pts/N: um link de porta serial nativa
//    (a libserialport recusa um device sem entrada em /sys/class/tty);
//  - ioctl TIOCMGET/TIOCMBIS/TIOCMBIC/TIOCMSET que o pty nao tem (linhas
//    DTR/RTS): sucesso, DTR e RTS ligados.
// gcc -shared -fPIC -O2 -o shim.so shim.c -ldl
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdarg.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <termios.h>
#include <unistd.h>

static const char PREFIX[] = "/sys/class/tty/pts/";
static const char TARGET[] = "../../devices/platform/serial8250/tty/ttyS0";

static int fake(const char *path) {
  return path && strncmp(path, PREFIX, sizeof(PREFIX) - 1) == 0 && !strchr(path + sizeof(PREFIX) - 1, '/');
}

int lstat(const char *path, struct stat *st) {
  static int (*real)(const char *, struct stat *);
  if (fake(path)) {
    memset(st, 0, sizeof(*st));
    st->st_mode = S_IFLNK | 0777;
    return 0;
  }
  if (!real) real = dlsym(RTLD_NEXT, "lstat");
  return real(path, st);
}

ssize_t readlink(const char *path, char *buf, size_t size) {
  static ssize_t (*real)(const char *, char *, size_t);
  if (fake(path)) {
    size_t n = strlen(TARGET);
    if (n > size) n = size;
    memcpy(buf, TARGET, n);
    return (ssize_t)n;
  }
  if (!real) real = dlsym(RTLD_NEXT, "readlink");
  return real(path, buf, size);
}

int ioctl(int fd, unsigned long req, ...) {
  static int (*real)(int, unsigned long, ...);
  va_list ap;
  va_start(ap, req);
  void *arg = va_arg(ap, void *);
  va_end(ap);
  if (!real) real = dlsym(RTLD_NEXT, "ioctl");
  int r = real(fd, req, arg);
  if (r < 0 && (errno == ENOTTY || errno == EINVAL) &&
      (req == TIOCMGET || req == TIOCMBIS || req == TIOCMBIC || req == TIOCMSET)) {
    if (req == TIOCMGET && arg) *(int *)arg = TIOCM_DTR | TIOCM_RTS;
    errno = 0;
    return 0;
  }
  return r;
}
