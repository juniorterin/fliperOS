// FliperOS: the few log macros the GGPO copy from Flycast uses, for the FBNeo build.
#pragma once
#include <cstdio>
namespace LogTypes { enum LOG_LEVELS { LNOTICE = 1, LERROR, LWARNING, LINFO, LDEBUG }; }
#ifndef MAX_LOGLEVEL
#define MAX_LOGLEVEL LogTypes::LWARNING
#endif
#define ERROR_LOG(t, ...) do { std::fprintf(stderr, "ggpo: " __VA_ARGS__); std::fputc('\n', stderr); } while (0)
#define WARN_LOG(t, ...) ERROR_LOG(t, __VA_ARGS__)
#define INFO_LOG(t, ...) do {} while (0)
#define DEBUG_LOG(t, ...) do {} while (0)
#define NOTICE_LOG(t, ...) do {} while (0)
