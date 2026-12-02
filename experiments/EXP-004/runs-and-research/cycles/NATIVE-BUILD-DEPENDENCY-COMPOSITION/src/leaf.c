#include <gmp.h>
#include <stdio.h>
#include <zlib.h>
#include <zstd.h>
int main(void) {
    mpz_t z;mpz_init_set_ui(z,37);mpz_nextprime(z,z);
    printf("%lu %lu %u\n",mpz_get_ui(z),crc32(0,(const unsigned char *)"world",5),ZSTD_versionNumber());
    mpz_clear(z);return 0;
}
