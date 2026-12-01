#include <stdio.h>
void coeff(int n,char *out);
unsigned long transport(const char *in);
int stack_case(int n) {
    char text[1024];
    coeff(n,text);
    unsigned long check=transport(text);
    if(!check) return 2;
    printf("%s %lu\n",text,check);return 0;
}
