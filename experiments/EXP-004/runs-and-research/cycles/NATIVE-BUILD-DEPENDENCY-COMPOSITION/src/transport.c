#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <gmp.h>
#ifdef BACKEND_ZSTD
#include <zstd.h>
#else
#include <zlib.h>
#endif
unsigned long transport(const char *in) {
    unsigned char packed[2048], decoded[2048];
    size_t len = strlen(in);
#ifdef BACKEND_ZSTD
    size_t used=ZSTD_compress(packed,sizeof(packed),in,len,1);
    if (ZSTD_isError(used)) return 0;
    size_t out=ZSTD_decompress(decoded,sizeof(decoded),packed,used);
    if (ZSTD_isError(out) || out!=len) return 0;
#else
    uLongf used=sizeof(packed), out=sizeof(decoded);
    if (compress2(packed,&used,(const unsigned char *)in,(uLong)len,1)!=Z_OK) return 0;
    if (uncompress(decoded,&out,packed,used)!=Z_OK || out!=len) return 0;
#endif
    if(memcmp(decoded,in,len))return 0;
    uint32_t h=2166136261u;
    for (size_t j=0;j<len;j++) h=(h^decoded[j])*16777619u;
    mpz_t check; mpz_init_set_ui(check,h%997);
    mpz_nextprime(check,check);
    unsigned long result=mpz_get_ui(check);
    mpz_clear(check);return result;
}
