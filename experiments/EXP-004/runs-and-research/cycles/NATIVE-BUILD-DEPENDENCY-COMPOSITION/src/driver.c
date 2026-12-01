#include <stdlib.h>
int stack_case(int n);
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    int n=atoi(argv[1]);
    if(n<0 || n>100)return 3;
    return stack_case(n);
}
