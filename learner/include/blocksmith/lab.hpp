#pragma once
#include <string>
#include <string_view>

namespace blocksmith {
// Each lab is compiled independently. Return the exact text in its contract.
// The runner supplies the entire input, including embedded newlines.
std::string solve(std::string_view input);
}
