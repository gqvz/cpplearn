// BLOCKSMITH_TODO: implement this required investigation.
// Use static_assert on decltype(auto_value) for auto auto_value{1} and on decltype(list_value) for auto list_value = {1}. Confirm the former is int and the latter is std::initializer_list<int>. Also test auto bad{1,2} as an expected rejection in a separate source. Print: brace deduction checked\n.
int main() { return 0; }
