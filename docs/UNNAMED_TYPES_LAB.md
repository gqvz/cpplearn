# Stage 63: unnamed types and language extensions

Read RIP Tutorial chapter 139, printed 810–811 / PDF 853–854. Both body pages
were reviewed. Separate an unnamed class type, an object of that type, a type
alias, and an anonymous member extension.

For **63.unnamed_objects**, declare a local unnamed aggregate holding a chunk
coordinate and visit its fields. Create two otherwise identical unnamed class
definitions and investigate their distinct type identities with `decltype` and
`std::is_same_v`. Explain why member names and layout do not make unrelated
class types interchangeable. Use a named type when an interface needs a stable
spelling across translation units.
[C++20 class declarations](https://timsong-cpp.github.io/cppwp/n4861/class.pre).

For **63.unnamed_aliases**, define an unnamed coordinate type through `typedef`
and through a C++11 `using` declaration. Declare an object later, demonstrating
why the PDF's unconditional "must be instantiated where defined" wording is
too strong. Copy and destroy objects of that type. Distinguish the absence of
a class name for explicitly naming constructors/destructors from implicit
special member functions, which still exist. Compare a named struct's public
constructor interface with an aggregate alias.

For **63.anonymous_members**, compile a nested unnamed struct member with
promoted field names under C++20 strict/pedantic mode and under the compiler's
extension mode. Preserve actual diagnostics and document the accepted language
mode. Repair it by giving the member a name and accessing `record.anchor.x`.
An accepted extension is not proof of portable C++20.
[GCC unnamed-field extension documentation](https://gcc.gnu.org/onlinedocs/gcc/Unnamed-Fields.html).

For **63.anonymous_union**, place an anonymous union of integer alternatives
inside a named record. Demonstrate injected member names and a rejected name
collision in a separate compilation. Track its active alternative and read only
that alternative; changing how a field is named does not remove lifetime rules.
Compare anonymous unions' standard status and restrictions with the anonymous
struct extension. [C++20 anonymous unions](https://timsong-cpp.github.io/cppwp/n4861/class.union.anon).

These small investigations belong in companion files, not a forced redesign
of the server's named coordinates or packet types. Submit their code, compile
commands, diagnostics, and explanation as the four distinct required reviews.

Conceptual hint: a type can exist without a tag name. Structural hint: vary
type naming and object naming separately. Pseudocode hint: declare; investigate
identity; compile under strict and extension modes; repair promoted-member
access; inspect only the active union member.
