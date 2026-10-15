// BLOCKSMITH_TODO: implement this required investigation.
// Store a lambda that owns a std::unique_ptr by move capture into std::function<void()>. The compile must be rejected because std::function requires a CopyConstructible target; do not replace the capture with shared ownership. In your review, distinguish this C++20 type from the C++23 std::move_only_function.
int main() { return 0; }
