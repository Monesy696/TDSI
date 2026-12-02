#include <gmp.h>
#include <stdio.h>
void coeff(int n,char *out) {
    mpz_t z; mpz_init(z); mpz_ui_pow_ui(z,5,(unsigned)n); mpz_sub_ui(z,z,1);
    mpz_get_str(out,10,z); mpz_clear(z);
}
