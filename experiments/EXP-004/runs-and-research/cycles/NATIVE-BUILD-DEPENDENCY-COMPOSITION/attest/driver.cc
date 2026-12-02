#include <cstdlib>
extern "C" int report_case(int n);
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    const int n=std::atoi(argv[1]);
    if(n<0||n>100)return 3;
    return report_case(n);
}
