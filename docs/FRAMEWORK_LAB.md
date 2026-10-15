# Required test-framework comparison

At stage 06, investigate assertions, fixtures, and failure diagnostics; return
to this executable comparison after implementing the stage 07 codec. Two
targets isolate Google Test and Catch without adding either to the server.
The versions are pinned to GTest 1.18.0 and Catch2 3.8.1; CMake never downloads
packages. Install/build them during setup and retain their install directories
for offline work. Configure with `-DBLOCKSMITH_FRAMEWORK_LABS=ON`.

Replace the failing placeholders in `learner/frameworks/` with the same checks
in both frameworks: 127 versus 128, negative five-byte encodings, an incomplete
prefix, and an invalid fifth byte. Use a fixture or section to share setup,
include a deliberately wrong expected value in a temporary investigation, and
compare both failure reports. Restore the correct test before final validation.

Run `cmake --build build --target gtest_comparison catch_comparison` and
`ctest --test-dir build -R comparison --output-on-failure` when both packages are
available. A missing package is reported during configure and that executable
investigation is unsupported. Supply required analysis of the corresponding
API and expected diagnostics; absence of a target is never a passing test.
Record the two package versions and compiler in your stage 06 review.

Explain assertion fatality, exception checks, parameterized tests versus
sections, fixture lifetimes, and CMake linking of a supplied test main. Compare
with the dependency-free `require` helper in `tests/protocol_unit.cpp`. Do not
link two test mains into one executable or assert undefined-behavior output.
