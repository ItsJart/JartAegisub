#include "source_patch/jart_remove_inline_comments.h"
#include <cassert>
int main() {
 using jart::remove_inline_comments;
 assert(remove_inline_comments("{\\an8}Привет!{Hello}") == "{\\an8}Привет!");
 assert(remove_inline_comments("{\\i1}A{\\i0}{foo\\Nbar}") == "{\\i1}A{\\i0}");
 assert(remove_inline_comments("a{unfinished") == "a{unfinished");
 assert(remove_inline_comments("a{comment\\b1}b") == "a{comment\\b1}b");
 assert(remove_inline_comments("a{=123}b") == "a{=123}b");
 assert(remove_inline_comments("{one}{two}a") == "a");
 assert(remove_inline_comments("a{\\pos(640,100)}b") == "a{\\pos(640,100)}b");
}
