/* THE INFERENCE LAW, as given (laws/inference.txt): one expression, size 5, "sphere: minimal in D∩I".
   x = A | B<<8 | C<<16;  D = 255 & ((x >> 8) + ((x >> 16) - x)) = (B + C - A) mod 256.
   Self-check: every one of the 2^24 three-byte inputs (and the bytes above them do not matter).
   BUILD  cc -O2 -Wall -Wextra -Werror -o inference inference.c */
#include <stdio.h>
#include <stdint.h>
static inline int32_t inference(int32_t x){ return 255 & ((x >> 8) + ((x >> 16) - x)); }
int main(void)
{   long bad = 0, high = 0; int32_t x;
    for (x = 0; x < (1 << 24); x++) {
        int a = x & 255, b = (x >> 8) & 255, c = (x >> 16) & 255;
        if (inference(x) != ((b + c - a) % 256 + 256) % 256) bad++;
        if (inference(x) < 0 || inference(x) > 255) bad++; }
    for (x = 0; x < (1 << 24); x += 4099)            /* a fourth byte changes nothing */
        if (inference(x | (0x5A << 24)) != inference(x)) high++;
    printf("THE INFERENCE LAW -- self-check\n");
    printf("    D == (B + C - A) mod 256 on all 2^24 inputs, in 0..255   %s\n", bad ? "FAIL" : "ok");
    printf("    a fourth byte never changes D                             %s\n", high ? "FAIL" : "ok");
    printf("\n  %s\n", (bad || high) ? "NOT CLEAN" : "CLEAN");
    return (bad || high) != 0; }
