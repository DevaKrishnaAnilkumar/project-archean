#include "c11_mechanism.hpp"
int main(int argc, char** argv) {
    if(argc != 2) return 2;
    fs::path root=argv[1];
    if(fs::exists(root)) throw std::runtime_error("Output exists");
    fs::create_directory(root);
    int seed, arm, overhead, fixture; double q; std::string path;
    while(std::cin >> path >> seed >> arm >> overhead >> q >> fixture) {
        if(path.find_first_not_of("0123456789_")!=std::string::npos || fs::exists(root/path)) return 2;
        if(arm<0 || arm>3 || overhead<0 || overhead>32 || (q!=.5 && q!=.85)) return 2;
        run_b(root/path,seed,Setting{0,5,128,overhead,q},arm,fixture);
    }
    return std::cin.eof()?0:2;
}
