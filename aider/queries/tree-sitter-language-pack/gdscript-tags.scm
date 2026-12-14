; Definitions

(class_name_statement
  name: (name) @name.definition.class) @definition.class

(class_definition
  name: (name) @name.definition.class) @definition.class

(function_definition
  name: (name) @name.definition.function) @definition.function

(signal_statement
  name: (name) @name.definition.signal) @definition.signal

(enum_definition
  name: (name) @name.definition.enum) @definition.enum

; Constants and member variables (not locals declared inside function bodies)
(source
  (const_statement
    name: (name) @name.definition.constant) @definition.constant)

(class_body
  (const_statement
    name: (name) @name.definition.constant) @definition.constant)

(source
  (variable_statement
    name: (name) @name.definition.variable) @definition.variable)

(class_body
  (variable_statement
    name: (name) @name.definition.variable) @definition.variable)

; References

; helper(1)
(call
  (identifier) @name.reference.call) @reference.call

; obj.method(1), Foo.new()
(attribute_call
  (identifier) @name.reference.call) @reference.call

; Global.some_member, Foo.CONST: a capitalised base is a class or an autoload
(attribute
  .
  (identifier) @name.reference.class
  (#match? @name.reference.class "^[A-Z]"))

; extends Foo, var x: Foo, func f() -> Foo
(type
  (identifier) @name.reference.class
  (#match? @name.reference.class "^[A-Z]"))
