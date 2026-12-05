#include "io.hpp"
#include "sha256.hpp"

#include <iostream>

int main(int argc, char** argv) {
  try {
    if (argc == 3 && std::string(argv[1]) == "request") {
      std::cout << qfli::toolchain::read_owned_request(argv[2]);
    } else if (argc == 4 && std::string(argv[1]) == "digest") {
      auto root = qfli::toolchain::open_owned_directory(argv[2], true);
      auto file = qfli::toolchain::open_owned_file_at(root.get(), argv[3]);
      std::cout << qfli::toolchain::sha256(
        qfli::toolchain::read_bounded(file.get(), 33554432)) << '\n';
    } else {
      return 2;
    }
    return 0;
  } catch (const qfli::toolchain::IoError&) {
    std::cerr << "Unsafe toolchain input\n";
    return 2;
  }
}
