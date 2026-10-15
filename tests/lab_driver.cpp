#include "blocksmith/lab.hpp"
#include <exception>
#include <iostream>
#include <iterator>
#include <string>

int main() {
    const std::string input{std::istreambuf_iterator<char>{std::cin}, {}};
    try {
        std::cout << blocksmith::solve(input);
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "lab exception: " << error.what() << '\n';
        return 2;
    } catch (...) {
        std::cerr << "lab threw a non-standard exception\n";
        return 3;
    }
}
