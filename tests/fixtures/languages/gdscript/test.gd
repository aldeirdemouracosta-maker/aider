class_name Calculator
extends Node

signal result_changed(value)

enum Mode { ADD, SUBTRACT }

const MAX_VALUE := 1000

var total: int = 0


func add(a: int, b: int) -> int:
	return a + b


func accumulate(value: int) -> void:
	total = add(total, value)
	result_changed.emit(total)


class Memory:
	var stored: int = 0

	func recall() -> int:
		return stored
