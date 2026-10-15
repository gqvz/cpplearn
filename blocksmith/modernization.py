"""Original minimal C++23 capability probes for the frozen overview's 20 rows.

These detect compiler/library availability. They do not implement the learner's
modernization exercises and do not establish server correctness.
"""
FEATURES = [
    ("constexpr-math", "constexpr cmath/cstdlib", "#include <cmath>\n#include <cstdlib>\nstatic_assert(std::abs(-3)==3); static_assert(std::isfinite(1.0));\nint main(){}", []),
    ("constexpr-unique-ptr", "constexpr unique_ptr", "#include <memory>\nconstexpr int f(){ auto p=std::make_unique<int>(3);return *p;}\nstatic_assert(f()==3);int main(){}", []),
    ("explicit-object", "explicit object parameter", "struct X{int n=2;int get(this const X& self){return self.n;}};\nint main(){return X{}.get()!=2;}", []),
    ("fixed-floats", "fixed-width floating types", "#include <stdfloat>\nint main(){std::float32_t v=1.0f;return v!=1.0f;}", []),
    ("print", "print and println", "#include <print>\nint main(){std::println(\"supported\");}", []),
    ("size-suffix", "size and signed-size literals", "#include <cstddef>\n#include <type_traits>\nstatic_assert(std::is_same_v<decltype(2uz),std::size_t>);\nstatic_assert(std::is_signed_v<decltype(2z)>);int main(){}", []),
    ("multidimensional-subscript", "multidimensional subscript", "struct Grid{int operator[](int x,int y)const{return x*3+y;}};\nint main(){return Grid{}[1,2]!=5;}", []),
    ("mdspan", "mdspan", "#include <mdspan>\nint main(){int a[6]{};std::mdspan<int,std::extents<std::size_t,2,3>> g(a);g[1,2]=4;return a[5]!=4;}", []),
    ("elifdef", "elifdef and elifndef", "#define SELECTED\n#if 0\n#error unexpected\n#elifdef SELECTED\nint main(){}\n#elifndef SELECTED\n#error unexpected\n#endif", []),
    ("warning", "warning directive", "#warning Blocksmith capability probe\nint main(){}", []),
    ("stacktrace", "stacktrace", "#include <stacktrace>\nint main(){auto trace=std::stacktrace::current();return trace.max_size()==0;}", ["-lstdc++exp"]),
    ("standard-modules", "std and std.compat modules", "import std;\nimport std.compat;\nint main(){std::vector<int> v{1};return v.size()!=1;}", ["-fmodules"]),
    ("static-call-subscript", "static call and subscript operators", "struct Ops{static int operator()(int x){return x+1;}static int operator[](int x){return x+2;}};\nint main(){return Ops{}(1)!=2 || Ops{}[1]!=3;}", []),
    ("constexpr-bitset", "constexpr bitset", "#include <bitset>\nconstexpr bool f(){std::bitset<4> b;b.set(2);return b.count()==1&&b.test(2);}\nstatic_assert(f());int main(){}", []),
    ("expected", "expected", "#include <expected>\nint main(){std::expected<int,int> good{3},bad{std::unexpected(2)};return !good||bad.has_value();}", []),
    ("ranges-search", "ranges starts_with ends_with contains", "#include <algorithm>\n#include <array>\nint main(){std::array a{1,2,3};std::array b{1,2};std::array c{2,3};return !std::ranges::starts_with(a,b)||!std::ranges::ends_with(a,c)||!std::ranges::contains(a,2);}", []),
    ("string-contains", "string and string_view contains", "#include <string>\n#include <string_view>\nint main(){return !std::string(\"chunk\").contains(\"unk\")||!std::string_view(\"chunk\").contains('c');}", []),
    ("to-underlying", "to_underlying", "#include <utility>\nenum class Block:unsigned{stone=1};static_assert(std::to_underlying(Block::stone)==1);int main(){}", []),
    ("unreachable", "unreachable", "#include <utility>\nint checked(int v){if(v==1)return 0;std::unreachable();}\nint main(){return checked(1);}", []),
    ("unknown-reference-constexpr", "unknown pointers/references in constant expressions", "#include <cstddef>\ntemplate<class T,std::size_t N>constexpr std::size_t extent(T(&)[N]){return N;}\nvoid inspect(int(&a)[3]){static_assert(extent(a)==3);}\nint main(){int a[3]{};inspect(a);}", []),
]
