#include <gmpxx.h>
#include <iostream>
extern "C" int stack_case(int n);
extern "C" int report_case(int n) {
    if (stack_case(n)) return 2;
    mpz_class y; mpz_fac_ui(y.get_mpz_t(),(unsigned)n);
    std::cout << y << '\n';
    return 0;
}
