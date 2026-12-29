/* Fatal-signal handlers for the native drivers (C and C++).
 *
 * A decoder that crashes must not raise a macOS crash report (and with it a "quit
 * unexpectedly" dialog), but the harness must still see the crash. On SIGSEGV, SIGBUS,
 * SIGABRT, SIGFPE or SIGILL the handler writes "diff-driver: fatal signal N" to stderr and
 * calls _exit(128 + N). It runs on an alternate stack, so a stack overflow reaches it too.
 *
 * Under AddressSanitizer the harness sets allow_user_segv_handler=0, so ASan keeps its own
 * SIGSEGV, SIGBUS and SIGFPE handlers and prints its report; with abort_on_error=0 it then
 * exits instead of aborting. SIGABRT and SIGILL, which ASan leaves alone, come here. */
#ifndef DIFF_CRASH_H
#define DIFF_CRASH_H

#include <signal.h>
#include <stdlib.h>
#include <unistd.h>

static void diff_fatal_signal(int signum) {
    char message[] = "diff-driver: fatal signal 00\n";
    message[sizeof message - 4] = (char)('0' + signum / 10 % 10);
    message[sizeof message - 3] = (char)('0' + signum % 10);
    (void)!write(2, message, sizeof message - 1);
    _exit(128 + signum);
}

static void diff_install_crash_handlers(void) {
    static char alternate[1 << 16];
    stack_t stack;
    stack.ss_sp = alternate;
    stack.ss_size = sizeof alternate;
    stack.ss_flags = 0;
    sigaltstack(&stack, 0);
    const int signals[] = {SIGSEGV, SIGBUS, SIGABRT, SIGFPE, SIGILL};
    for (unsigned i = 0; i < sizeof signals / sizeof signals[0]; i++) {
        struct sigaction action;
        sigemptyset(&action.sa_mask);
        action.sa_flags = SA_ONSTACK;
        action.sa_handler = diff_fatal_signal;
        sigaction(signals[i], &action, 0);
    }
}

#endif
