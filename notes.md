# Python Notes

# I made these notes while listening to the classes. Projects should mainly use the concepts covered here; shared/reusable project framework code may introduce a few additional standard Python, Pandas, or plotting concepts.




## Variable names cannot start with a number

Python treats names that start with a digit as numeric literals, so a name such as `7A` is invalid. The parser would read the `7` as a number and then encounter `A`, which cannot continue that number.

- Valid: `score7`, `item2`
- Invalid: `7A`, `2nd_item`

Digits are allowed after the first character of a variable name.

## Compiler vs. interpreter

- A **compiler** translates a program before it runs. Depending on the language and toolchain, it may produce machine code or another form of output, such as an executable.
- An **interpreter** runs a program by interpreting its instructions as the program executes. The exact process varies by language implementation.

## Why `elif` instead of `else if`?

Python defines `elif` as the keyword for an additional condition in an `if` statement. It is equivalent in purpose to writing an `if` inside an `else` block, but avoids the extra nesting:

```python
if condition_a:
    ...
elif condition_b:
    ...
else:
    ...
```

In languages such as C and C++, `else if` is commonly used for the same pattern.

## The `input()` function

`input()` always returns a string. When that string is converted to a Boolean:

- An empty string (`""`) becomes `False`.
- Any non-empty string becomes `True`.

For example, `bool(input())` returns `True` if the user types `0`, because `"0"` is a non-empty string. To check whether the user entered the numeric value zero, convert the input first:

```python
bool(int(input()))
```

## Left and right shift operators

For non-negative integers, shifting by `n` bits is equivalent to multiplying or floor-dividing by `2**n`:

- `x << n` shifts left (equivalent to `x * 2**n`).
- `x >> n` shifts right (equivalent to `x // 2**n`).

Examples:

```python
10 << 2  # 10 * 2**2 = 40
10 << 3  # 10 * 2**3 = 80

10 >> 2  # 10 // 2**2 = 2
10 >> 3  # 10 // 2**3 = 1
```

## Comparisons and conditional statements

Comparison operators produce Boolean values: `>`, `<`, `>=`, `<=`, `==` (equal), and `!=` (not equal). An `if` branch runs when its condition is true; `else` handles the other case. Use `elif` for additional cases. For example, the age example in `main.py` separates minors, adults, and senior citizens:

```python
if age <= 18:
    print("Minor")
elif age >= 19 and age < 60:
    print("Major")
else:
    print("Senior citizen")
```

`and` combines conditions and is a Boolean operator. The expression `x % 2 == 0` checks whether `x` is even: `%` gives the remainder after division. The `else` branch can then handle odd numbers.

## Bitwise operators and Boolean logic

`&` and `|` are bitwise operators: they combine corresponding binary digits of integers. For example, `10 | 4` is `14`, and `10 & 4` is `0`. They are different from the Boolean operators `and` and `or`, which combine truth values. In Python, `0` is false and `1` is true, so `1 and 0` evaluates to `0` (a false value).

## `while` loops, integer division, and digit operations

A `while` loop repeats as long as its condition remains true. Integer floor division, `//`, removes the last decimal digit of a positive integer when dividing by 10; `% 10` gets that last digit. Repeating these operations lets a program count or sum the digits:

```python
temp = number
count = 0
while temp > 0:
    temp //= 10
    count += 1
```

To sum digits, add `temp % 10` to a running total before doing `temp //= 10`. Save the original number in another variable if it needs to be printed after the loop, since the loop changes `temp`. These examples assume a positive integer; zero and negative inputs need extra handling.

## `range()` and `for` loops

`range(start, stop, step)` generates integers beginning at `start`, moving by `step`, and stopping before `stop`. The step defaults to 1 when omitted. A negative step counts downward, as in `range(10, 1, -2)`, which produces `10, 8, 6, 4, 2`. A `for` loop can visit each generated value or each item in a collection.

## Lists, indexing, and nested lists

Lists are ordered and mutable: their items can be read by index and reassigned. Indexes start at 0, so `l[3]` is the fourth item. A list can contain another list; `l[3][0]` selects the first item in the nested list at index 3, and assigning to it changes the original nested list.

Use `len(l)` to get the number of top-level items. A loop such as `for i in range(len(l))` can use indexes, while `for ele in l` visits the items directly. If an item is itself a list, printing or visiting the outer list yields that nested list as one item; an additional loop is needed to visit its contents individually.

## Formatted strings

An f-string starts with `f` before the quote and inserts values written inside braces, such as `f"The number is {number}"`. It is useful for including a variable's value in a message.

## Printing list items and nested lists

In `l = [10, 20, 30, [40, 50, 60]]`, the outer list has four items. The nested list is one item in the outer list. A loop such as `for ele in l: print(ele)` prints one outer item per call, so the nested list is displayed with brackets and commas:

```text
10
20
30
[40, 50, 60]
```

To visit the nested values individually, use another loop for that inner list. `print(value, end=" ")` prints a space after the value instead of ending the line; by default, `print()` ends with a newline.

## List methods: `append`, `extend`, `pop`, `remove`, and `count`

- `list.append(item)` adds `item` as one item at the end. If `item` is a list, that whole list becomes a nested item.
- `list.extend(iterable)` adds each item from an iterable to the end. For example, `l.extend([80])` adds the integer `80`, while `l.extend([[10, 20, 30]])` adds one nested list. The argument can be any iterable, not only a list.
- `list.pop(index)` removes and returns the item at the given index. If the index is omitted, it removes and returns the last item.
- `list.remove(value)` removes the first matching value, and raises `ValueError` if the value is not present.
- `list.count(value)` counts matching items in that list itself; it does not search inside nested lists. For example, `[1, 2, 3, [3, 4, 5]].count(3)` is `1` because only one top-level item equals `3`.

These methods change the list in place. `append` and `extend` return `None`; use them as statements rather than assigning their result back to the list.

## Sets

- `{}` creates an empty dictionary, not an empty set. Use `set()` to create an empty set.
- A set stores only one copy of each distinct value.
- Sets are unordered collections and do not support indexing or slicing.
- Use `set(iterable)` to make a set from a list, tuple, or another iterable. For example, `set([1, 2, 2])` produces a set containing `1` and `2`.

### Converting between lists and sets

`list(iterable)` converts an iterable into a list. It does not remove duplicates:

```python
list((1, 1, 2))  # [1, 1, 2]
```

Converting a list to a set removes duplicates, but the set does not preserve the list's order. Converting that set back to a list gives a list with unique values, in an unspecified order:

```python
numbers = [10, 5, 5, 2, 10]
unique_numbers = list(set(numbers))
```

To remove duplicates while preserving the original order, use `dict.fromkeys()`:

```python
unique_numbers = list(dict.fromkeys(numbers))  # [10, 5, 2]
```

## Sorting and reversing lists

`list.sort()` sorts a list in place and returns `None`. Call it first, then print the list:

```python
s = [3, 1, 2]
s.sort()
print(s)  # [1, 2, 3]
```

Calling `print(s.sort())` prints `None`, because `print()` displays the return value of `sort()`. This applies to `list.reverse()` too: it reverses the list in place and returns `None`.

Sets do not have a `.sort()` method. To get a sorted list from a set, use `sorted(s)`. It returns a new list:

```python
s = {3, 1, 2}
print(sorted(s))  # [1, 2, 3]
```


## Dictionaries

- Dictionary keys are unique. Assigning a new value to an existing key replaces its previous value.
- Values can be of any type. Keys must be hashable; lists and sets cannot be keys because they are mutable and unhashable.
- Tuples can be keys if all their items are hashable.

```python
scores = {"Asha": 10}
scores["Asha"] = 15  # The value for "Asha" is now 15.
```


# assignments
- print highest number in the list without sorting the list
- print second highest number in the list without sorting and without removing duplicates
- spiral matrix
- print sum of all the elements in the given list
- print trace of the matrix for the given matrix
- check if the input number is prime or not
- print all the prime numbers btw 1 and 1000
- print count of prime numbers btw 1 and 1000

## Strings and character checks

Strings are sequences of characters. `in` checks whether a substring occurs in a string, `.lower()` converts letters to lowercase, and `[::-1]` creates a reversed string. Comparing a normalized string with its reverse is one way to check for a case-insensitive palindrome:

```python
word.lower() == word[::-1].lower()
```

String methods such as `.isdigit()`, `.isalpha()`, `.isupper()`, and `.islower()` classify characters. A loop can use these checks to count digits, letters, uppercase letters, lowercase letters, or other characters. Spaces and punctuation are neither alphabetic nor digits, so they fall into the 'other' category in a simple `if`/`elif`/`else` counter. `split()` separates a sentence on whitespace by default; `len(sentence.split())` counts the resulting words.

The password exercise in `new.py` checks for at least one uppercase letter, lowercase letter, digit, and other character, and requires a length of at least 10. Its character-counting loop is skipped for short passwords. The `checkpal` example compares characters from both ends moving inward; for an empty string or a one-character string, the loop does not run and the function reports a palindrome.

## Functions and arguments

A function defined with `def` runs its body when it is called. `return` sends a result back to the caller; reaching the end without a `return` gives the value `None`. Parameters can be supplied positionally or by keyword. Keyword arguments name the parameter, so their order in the call can differ from the function definition:

```python
def add_three(y, z, x):
    return x + y + z

add_three(x=20, y=10, z=5)
```

Functions can call themselves; this is recursion. A recursive function needs a base case that stops further calls, and each recursive call should move toward that case. The commented `summ` example reads a number on each call and stops when `count == n`.

## Generators and `yield`

Calling a function that contains `yield` creates a generator object; the function body runs as values are requested, such as with `next()` or a `for` loop. Each `yield` provides one value and suspends the function until the next request. A generator can also use `yield from` or loop over recursive results to yield values from nested calls.

The `function` example in `recursion.py` is an unfinished generator demonstration. It indexes `l[i]` before checking whether `i` is past the end, so it can raise `IndexError`; and `yield function(l, i+1)` yields another generator object instead of recursively yielding its values. It is not a working generator for the values greater than 100.

## Recursive traversal of nested lists

A recursive function can process a nested list by checking each item: process a non-list item directly, and call the function again for a list item. The `flatten` example in `recursion.py` uses this pattern to append all leaf values from `complex_list` to `output_list`, producing a flat list. It works for the shown list of lists. Since `output_list` is global, calling `flatten` again appends to the existing results; a reusable version could instead build and return a new list. `isinstance(item, list)` is generally preferred over `type(item) == list` when checking types.

## Modules and packages

A **module** is a Python file that can be imported. A **package** is a way to organize related modules, usually in a directory with package structure. `oops.py` imports `abstractmethod` from `abc` and aliases it as `abstract`; importing that name alone does not define an abstract class or method. Abstract methods are normally used with `ABC` and `@abstractmethod`.

## Classes, objects, and inheritance

A class definition creates a class object. Python executes the class body when it reaches the `class` statement, so a direct `print()` in the body runs then. A method body is only run when the method is called. Creating an instance calls `__init__` when one is defined. Instance methods conventionally take `self` first, and calls such as `obj.method()` pass the instance automatically.

The examples in `oops.py` demonstrate class attributes, constructors, instance methods, single inheritance, multiple inheritance, and a hierarchy where `Baap` has two parents and `Changu` and `Mangu` inherit from `Baap`. A subclass inherits accessible attributes and methods from its parent classes. Defining `__init__` in a subclass replaces the inherited initializer unless it explicitly calls a parent initializer, for example with `super().__init__()`; the `Changu` and `Mangu` constructors in the commented example do not call `Baap`'s constructor.

## Files in this practice set

- `main.py` contains commented exercises on input and conditionals, bitwise operations, loops, digits, lists, sets, sorting, dictionaries, and a recursive sum function. Most lines are comments, so running the file only executes active, uncommented statements.
- `new.py` contains commented string exercises for palindrome checks, character counts, password validation, and word counting.
- `oops.py` contains commented inheritance examples and an active import from `abc`.
- `recursion.py` contains a generator experiment and an active recursive list-flattening example, which prints the flattened values when run.

## Working with files

Python commonly opens files in read (`"r"`), write (`"w"`), and append (`"a"`) modes:

- Read mode lets a program read existing content. It does not allow writing.
- Write mode lets a program write to a file. Opening an existing file this way clears its previous content; later writes replace the content written earlier in the same run only if the program truncates or reopens the file.
- Append mode writes new content at the end of the file and keeps the existing content.

Use a `with` statement to open files so Python closes them when the block ends:

```python
with open("notes.txt", "r", encoding="utf-8") as file:
    contents = file.read()
```

### Assignment

Find out about the different file opening modes available in Python.

## Modules and imports

A **module** is a Python file containing functions, classes, or variables that can be imported. A **package** organizes related modules, usually in directories. For example:

```python
from src.operations.simple_operations import add
```

Here, `src` and `operations` are package directories, `simple_operations` is a module, and `add` is the imported function. Python must be able to find the module through its import search path.

## `*args` and argument unpacking

`*args` lets a function accept any number of positional arguments. Python collects them into a tuple:

```python
def add(*args):
    return sum(args)

add(10, 20, 30)  # args is (10, 20, 30)
```

`sum(args)` passes the tuple as one iterable. `sum(*args)` unpacks the values into separate arguments, which is not the intended use of `sum()` for multiple numbers. The built-in `sum()` accepts an iterable and an optional starting value.

## Assertions

The `assert` statement checks whether a condition is true. If it is true, execution continues; if it is false, Python raises `AssertionError`:

```python
assert add(10, 20) == 30
```

Assertions are useful for checking expected behavior in tests. They should not be used for essential production input validation because Python can disable them.

## Testing with pytest

`pytest` is a third-party Python testing framework. It discovers tests, runs them, and reports which passed or failed. It is not part of Python's standard library and must be installed separately:

```console
python -m pip install pytest
```

Run tests with either command:

```console
pytest
python -m pytest
```

`python -m pytest` runs pytest using the selected Python interpreter.

### Test discovery

By default, pytest looks for files named `test_*.py` or `*_test.py`. Within those files, it looks for functions whose names start with `test_`:

- `test_operations.py` and `operations_test.py` match the default file patterns.
- `def test_add():` matches the default function pattern.
- `operations.py` and `def check_add():` do not match those defaults.

Pytest searches directories and collects tests according to these rules and any project configuration. Test methods inside classes have additional naming rules.

### Running selected tests

```console
pytest test_sample_operations.py
pytest test_sample_operations.py::test_add
pytest -v
pytest --collect-only
```

These commands run one file, run one test function, show verbose results, or list collected tests without running them, respectively. Naming a file explicitly bypasses the default file naming pattern, but the function must still match the default pattern unless configuration changes it. For example, `pytest operations.py` can collect `test_add()` from that file but not `check_add()` by default.

### `pytest.ini`

`pytest.ini` is optional. Pytest already has default discovery rules, so the file is only needed to customize behavior. For example:

```ini
[pytest]
python_functions = test_* check_*
pythonpath = .
```

The first setting tells pytest to recognize functions named `test_*` and `check_*`. The second adds the project root to Python's import search path, which can help Python locate project packages and modules.

### Example test

```python
from src.operations.simple_operations import add


def test_add():
    assert add(10, 20, 30) == 60
    assert add(40, 50) == 90
```

A test file should define test functions; pytest discovers and calls them. There is no need to call `test_add()` manually at the bottom of the file.

## PyCharm, terminal, pip, and pytest

- **PyCharm** is an IDE for writing and managing Python code; it can display pytest results in its test runner.
- **Terminal** is where commands can be run.
- **pip** installs Python packages.
- **pytest** runs automated tests.
- **`.venv`** is a virtual environment that isolates project dependencies.

Python executes the code, pytest manages test discovery and execution, and PyCharm can display the results.

## Manual and automated testing

Calling `test_add()` directly runs that function in Python. If an assertion fails, Python raises `AssertionError`. Running `pytest` lets pytest find and run tests automatically, then provide a structured report.

Automated tests help verify expected behavior, check edge cases, detect bugs, and catch regressions after code changes. A passing test means its checked conditions passed; it does not guarantee that the entire program is bug-free.

## Key takeaways

- Write reusable code in modules and import it where needed.
- Use assertions in tests to check expected results.
- Follow pytest's naming rules, or configure them in `pytest.ini`.
- Run pytest from the terminal or through the IDE's test runner.


## NUMPY
NumPy is a Python library for working with numerical data. Its arrays let you apply an operation to every element at once.

```python
import numpy as np
```

### Creating and operating on arrays

Convert a list into an array with `np.array()`. Multiplying an array by `2` doubles each element, without a loop:

```python
values = [10, 20, 30, 40]

# A regular list would need a loop:
# for i in range(len(values)):
#     values[i] *= 2

arr = np.array([[1, 2, 34], [2, 3, 4], [5, 6, 7]])
doubled = arr * 2
print(doubled)
```

### Inspecting an array

Use these properties to learn about an array's structure and data:

```python
print(arr.ndim)   # Number of dimensions
print(arr.shape)  # Size along each dimension; here (3, 3)
print(arr.dtype)  # Element data type
```

### Making arrays with preset values

```python
print(np.zeros(10))        # Ten zeros
print(np.ones(10))         # Ten ones
print(np.full((2, 3), 100))  # A 2-by-3 array filled with 100
print(np.eye(3))           # A 3-by-3 identity matrix
```

The shape can have more than two dimensions. For example, this creates three 4-by-5 arrays of ones:

```python
arr3 = np.ones((3, 4, 5))
arr3 = arr3 * 100
```

### Generating sequences

`np.arange(start, stop, step)` counts by `step`, stopping before `stop`:

```python
print(np.arange(1, 20, 2))  # Odd numbers from 1 through 19
```

`np.linspace(start, stop, count)` returns the requested number of evenly spaced values, including both endpoints by default:

```python
print(np.linspace(1, 10, 3))  # [1. , 5.5, 10. ]
```

### Uninitialized and random values

```python
print(np.empty((2, 3)))
print(np.random.randint(2, 100, 6))
```

- `np.empty((2, 3))` allocates space without initializing the elements. The values are unspecified; they may look like leftover memory values, so do not rely on them being zero or repeated.
- `np.random.randint(2, 100, 6)` generates six random integers from 2 up to (but not including) 100.

### Array data types

NumPy uses a common data type for all elements in an array. When strings and a Boolean are mixed, NumPy converts them to strings:

```python
mixed = np.array(("hello", "students", True))
print(mixed)
print(mixed.dtype)
```

For a Unicode string dtype such as `<U8`, the number indicates the maximum string length allocated per element; here, `students` has eight characters.

### Changing an array's data type

Use `.astype()` to convert an array to another data type:

```python
arr1 = np.array([1, 2, 3, 4, 5, 6, 6, 8])
arr_int8 = arr1.astype(np.int8)
print(arr_int8.dtype)  # int8
```

### Selecting values with indexing and slicing

Slices use the form `array[start:stop]`. The start index is included, but the stop index is excluded:

```python
print(arr1[:4])   # First four elements
print(arr1[4:])   # From index 4 to the end
print(arr1[2:5])  # Indices 2, 3, and 4
```

For a two-dimensional array, use `[row, column]`. A colon (`:`) selects all rows or columns along that dimension:

```python
arr2d = np.random.randint(1, 100, (3, 4))  # 3 rows and 4 columns
print(arr2d)

print(arr2d[:, 1])    # Every row in the second column
print(arr2d[1, :])    # Every column in the second row
print(arr2d[1, 1:3])  # Columns at indices 1 and 2 of the second row
```

### Calculations across an array

NumPy provides functions for common calculations. The `axis` argument controls which dimension is reduced: for this 2D array, `axis=1` calculates a result for each row.

```python
print("Sum by row:", np.sum(arr2d, axis=1))
print("Maximum by row:", np.max(arr2d, axis=1))
print("Mean by row:", np.mean(arr2d, axis=1))
print("Standard deviation by row:", np.std(arr2d, axis=1))
print("Minimum by row:", np.min(arr2d, axis=1))
```

Use `np.sqrt()` to calculate the square root of each element. Convert to integers afterward if integer output is desired:

```python
sqrt_values = np.sqrt(arr2d).astype(int)
print(sqrt_values)
```

### Filtering with conditions

Comparisons produce a Boolean array. Use that Boolean array inside the brackets to select matching elements:

```python
print(arr2d > 30)          # True where an element is greater than 30
print(arr2d[arr2d >= 30])   # Elements that are at least 30
print(arr2d[arr2d > 30].size)  # Number of elements greater than 30
```

### Bitwise operations

For integer arrays, `|`, `&`, and `^` perform element-wise bitwise OR, AND, and XOR. These are bitwise operations, not Boolean logic:

```python
print("OR operation:", arr2d | 4)
print("AND operation:", arr2d & 4)
print("XOR operation:", arr2d ^ 4)
```

### Combining conditions and broadcasting

Use `&` for element-wise AND and `|` for element-wise OR when combining Boolean array conditions. Put each comparison in parentheses; Python's chained comparison syntax does not work element by element for NumPy arrays:

```python
in_range = (arr2d >= 20) & (arr2d <= 80)
print(arr2d[in_range])  # Values from 20 through 80, inclusive
```

NumPy can apply an operation to arrays with compatible shapes through **broadcasting**. Dimensions are compatible when they are equal or one of them is `1`. A 3-element vector therefore applies across the three columns of a `(2, 3)` array:

```python
arr2d = np.random.randint(1, 100, (2, 3))
print(arr2d + (10, 5, 4))  # Add 10, 5, and 4 to each row's columns
print(arr2d[:4] + 10)      # Add 10 to each selected element
```

Element-wise arithmetic works on arrays and scalars. `/` produces floating-point division; `//` is floor division:

```python
print(arr2d - 10)
print(arr2d * 10)
print(arr2d / 10)
print(arr2d // 10)
print(arr2d % 10)
```

### Reshaping, transposing, and combining arrays

`flatten()` returns a one-dimensional copy of an array. `reshape()` changes its dimensions while preserving the number and order of elements; the requested shape must have the same total number of elements. `.T` transposes a 2D array, swapping its rows and columns:

```python
arr = np.random.randint(1, 100, (2, 3))
print(arr.flatten())
print(arr.reshape(3, 2))
print(arr.T)
```

`np.concatenate()` joins arrays along an existing axis. Their dimensions must match except along the axis being joined. `np.split()` divides an array into the requested number of equal sections when given an integer:

```python
left = np.random.randint(1, 100, (2, 3))
right = np.random.randint(1, 100, (2, 3))
values = np.random.randint(1, 100, 6)

print(np.concatenate((left, right), axis=1))  # Join columns
print(np.concatenate((left, right), axis=0))  # Join rows
print(np.split(values, 3))                    # Three equal sections
```

### Sorting, unique values, and index helpers

`np.sort()` returns a sorted array, and `np.unique()` returns the sorted distinct values. `np.where(condition)` returns the indices where the condition is true. `np.argmax()` and `np.argmin()` return the index of the maximum or minimum; for a multidimensional array, the default is to treat it as flattened:

```python
values = np.array([4, 2, 4, 7, 1, 7])
print(np.sort(values))
print(np.unique(values))
print(np.where(values > 5))
print(np.argmax(values))
print(np.argmin(values))
```

### Missing values and NaN-aware calculations

`np.nan` represents a floating-point “not a number” value. `np.isnan()` identifies NaNs. The `np.nan*` functions below ignore NaN entries when calculating:

```python
values = np.array([10, 20, np.nan, 40, 50])
print(np.isnan(values))
print(np.nansum(values))
print(np.nanmin(values))
print(np.nanmax(values))
print(np.nanmean(values))
```

### Matrix multiplication and memory usage

`np.matmul(a, b)` and `a @ b` perform matrix multiplication, which is different from element-wise multiplication with `*`. The inner dimensions must match; for example, a `(2, 2)` matrix can multiply another `(2, 2)` matrix:

```python
a = np.array([[10, 20], [30, 40]])
b = np.array([[10, 20], [30, 40]])
print(np.matmul(a, b))
print(a @ b)
```

The `.dtype` attribute gives the array's element type. `.nbytes` reports the number of bytes used by the array's elements. Converting to a smaller integer type can reduce this storage, but only use a type that can represent all the values without overflow:

```python
print(a.dtype)
print(a.nbytes)

small_a = a.astype(np.int8)
print(small_a.dtype)
print(small_a.nbytes)
```

## Data processing architecture: medallion layers

The medallion architecture organizes data processing into three layers:

- **Bronze:** Ingest and retain raw or lightly processed data. Typical work includes reading data, basic type conversion, and small initial cleanups.
- **Silver:** Clean, validate, and transform the data into consistent, more reliable datasets.
- **Gold:** Prepare final, curated tables for analysis, reporting, and dashboards.

The next step after preparing the gold-layer tables is to build graphs and dashboards from them.

## PANDAS

Pandas is a Python library for working with tabular data. A **Series** is one-dimensional (like a single column), while a **DataFrame** is two-dimensional (rows and columns).

```python
import numpy as np
import pandas as pd

# A one-dimensional array can be used to create a Series.
values = np.array([1, 2, 3, 4, 5])
series = pd.Series(values)
print(series)
print(type(series))

# A dictionary maps each column name to its values.
data = {
    "id": [1, 2],
    "message": ["hi", "hello"],
}
df = pd.DataFrame(data)
print(df)
print(type(df))
```

Each value list in the dictionary becomes a DataFrame column, and the lists must have the same number of items. Here, `df` has two rows and two columns.

You can also create a two-dimensional NumPy array. In this example, the rows contain different kinds of values, so NumPy converts the numbers to strings to give the entire array one common data type:

```python
arr1 = np.array([
    [1, 2, 3, 4, 5],
    ["hi", "hello", "sujay", "tanmay", "puneet"],
])
print(arr1)
print(arr1.dtype)
```

Use a DataFrame when you want named columns and tabular data. A Series holds one-dimensional data, so convert a 2D array to a DataFrame or deliberately flatten it if treating every element as one sequence is what you want. `flatten()` makes a one-dimensional copy; it does not create named columns. For the mixed-type array above, flattening also leaves its elements as strings.

### Series calculations

A Series supports many convenient calculations directly:

```python
series = pd.Series([1, 2, 3, 4, 5])
print(series * 10)
print(series.max())
print(series.min())
print(series.mean())
```

### DataFrame labels, columns, and dimensions

A DataFrame has row index labels and column labels. Use `.loc` to select by labels and `.iloc` to select by integer positions. Neither returns an address; both return the selected value or a Series/DataFrame depending on the selection:

```python
df = pd.DataFrame({
    "id": [1, 2, 3],
    "message": ["hi", "hello", np.nan],
})

print(df.loc[1, "id"])   # Row label 1, column label "id" -> 2
print(df.iloc[1, 0])     # Second row, first column -> 2
print(df["id"])          # One column as a Series
print(df[["message", "id"]])  # Multiple columns as a DataFrame
```

With the default index, labels `0`, `1`, and `2` happen to match row positions. They can differ after filtering or reordering:

```python
filtered = df[df["id"] > 1]  # The remaining row labels are 1 and 2
print(filtered.loc[2, "id"])  # Label 2 -> 3
print(filtered.iloc[0, 0])    # First remaining row -> 2
```

`df[("messages", "id")]` treats the tuple as one column label; it does not select two columns, and this example has no `"messages"` column. Use a list of column names, such as `df[["message", "id"]]`. Tuple column labels are useful in the special case where the DataFrame has MultiIndex columns.

Useful DataFrame attributes include:

```python
print(df.shape)       # (rows, columns): (3, 2)
print(df.size)        # Total number of cells: 6
print(df.ndim)        # Number of dimensions: 2
print(df.dtypes)      # A Series containing each column's data type
print(df.columns)     # Column labels
print(df.to_numpy())  # Values as a NumPy array
```

`df.to_numpy()` is the explicit way to request a NumPy array of the values. A DataFrame can have different data types in different columns, so the resulting array may need a common dtype.

### Reading CSV files

`pd.read_csv()` returns a DataFrame. By default, it parses comma-separated columns and reads the header row for column names. `nrows` limits how many data rows are read:

```python
df = pd.read_csv(r"C:\path\to\JC-202503-citibike-tripdata1.csv", nrows=100)
print(df)
print(df.ndim)
print(df.shape)
print(df.columns)
```

The `r` prefix makes backslashes literal in a Windows path, so escape sequences such as `\n` are not interpreted. `\R` and `\S` are not Python escape sequences; `\n` and `\t` are. `nrows=100` reads at most the first 100 data rows, not counting the header. `df.columns` lists the columns loaded into this DataFrame. If `usecols` is supplied, it lists only those selected columns; without `usecols`, it lists all parsed columns.

The default separator is a comma, but CSV files can use other delimiters. Set `sep` to match the file. `usecols` selects columns for the returned DataFrame:

```python
df = pd.read_csv(
    r"C:\path\to\input.csv",
    sep="-",
    usecols=["student_id", "name"],
    nrows=5,
)
print(df)
print(df.columns)
```

Use `header` to choose which row supplies the column names. Its row number is zero-based, so `header=3` uses the fourth row as column names. In a simple file with three information lines before its header, those earlier lines are not returned as data:

```python
df = pd.read_csv(
    r"C:\path\to\input.csv",
    sep="-",
    header=3,
    usecols=["student_id", "name"],
    nrows=5,
)
```

### Converting data types and using Excel

Inspect the inferred column types with `.dtypes`. Convert columns when you need a specific type; for example, `float32` uses less memory than the default `float64`, and `pd.to_datetime()` converts date/time text into pandas datetime values:

```python
df = pd.read_csv(
    r"C:\Users\sujay\PycharmProjects\SkillClasses\input_data\JC-202503-citibike-tripdata1.csv",
    nrows=100,
)

print("Before casting")
print(df.dtypes)

coordinate_columns = ["start_lat", "start_lng", "end_lat", "end_lng"]
df[coordinate_columns] = df[coordinate_columns].astype("float32")
df["started_at"] = pd.to_datetime(df["started_at"])
df["ended_at"] = pd.to_datetime(df["ended_at"])

print("After casting")
print(df.dtypes)
```

Excel files can be written with `to_excel()` and read with `read_excel()`. The `index=False` option prevents pandas from writing the DataFrame index as an extra column. The `openpyxl` package is one engine pandas can use to read `.xlsx` files:

```python
xlsx_path = r"C:\Users\sujay\PycharmProjects\SkillClasses\input_data\JC-202503-citibike-tripdata1.xlsx"

df.to_excel(xlsx_path, index=False)
df_from_excel = pd.read_excel(xlsx_path, engine="openpyxl")
print(df_from_excel.head())
```

### Saving bronze and silver data as Parquet

Parquet is a columnar file format commonly used for storing data-processing layer outputs. The bronze layer below stores the ingested data after basic type conversions. `to_parquet()` and `read_parquet()` need a compatible Parquet engine, commonly `pyarrow` or `fastparquet`.

```python
bronze_path = r"C:\Users\sujay\PycharmProjects\SkillClasses\input_data\bronze_results.parquet"
df.to_parquet(bronze_path, index=False)

bronze_df = pd.read_parquet(bronze_path)
print(bronze_df.head())
```

The silver layer can select useful columns and add derived fields. Subtracting two datetime columns gives a timedelta; dividing by one minute expresses it in minutes. `.dt.date` extracts the calendar date from a datetime column:

```python
silver_df = bronze_df[
    ["ride_id", "started_at", "ended_at", "start_station_name", "end_station_name"]
].copy()

silver_df["trip_start_date"] = silver_df["started_at"].dt.date
silver_df["trip_duration_mins"] = (
    (silver_df["ended_at"] - silver_df["started_at"])
    / pd.Timedelta(minutes=1)
).round(2)
silver_df["start_station_name"] = silver_df["start_station_name"].str.upper()

silver_path = r"C:\Users\sujay\PycharmProjects\SkillClasses\input_data\silver_results.parquet"
silver_df.to_parquet(silver_path, index=False)
print(silver_df.head())
print(silver_df.dtypes)
```

Read the saved silver dataset to calculate summary statistics by trip start date. `.agg()` applies multiple aggregation functions to each group:

```python
silver_df = pd.read_parquet(silver_path)
daily_trip_durations = (
    silver_df.groupby("trip_start_date")["trip_duration_mins"]
    .agg(["min", "max", "mean"])
)
print(daily_trip_durations)
```

## project
- every project has generate_data.py file, it generates some random files to work on when you run it
- for required libraries, refer to requirements.txt, pip install -r [path of requirements.txt]
- -r means --requirements, which tells pip that install all the packages mentioned in this req file
- pytest is mandatory, every testcase must pass
- store project layer results in Parquet; the shared Gold publisher may also write convenient CSV copies of Gold tables
- dashboard, pipeline and run_pipeline will have the actual code
- we need to maintain a test file and perform tests
- we need to maintain bronze silver and gold files which serve their specific purposes of data cleaning and processing
- final readme has all the details regarding the projects


- when i want to group the output of a query into different groups, i will use group by 
- without groupby if i write a query it will give me the result considering the entire dataset

ex: select count(*) from students; will give me the count of all students
ex: select count(*) from students groupby department; will give me count of students for individual departements separately


# Matplotlib

- Matplotlib is used for drawing charts and visualizations. The usual import is `import matplotlib.pyplot as plt`.
- `plt.plot()` creates a line chart.
- `plt.bar()` creates a vertical bar chart.
- `plt.barh()` creates a horizontal bar chart.
- `plt.scatter()` creates a scatter plot.
- `plt.hist()` creates a histogram.
- `plt.boxplot()` creates a box plot.
- `plt.pie()` creates a pie chart.
- `plt.title()`, `plt.xlabel()`, `plt.ylabel()`, `plt.legend()`, and `plt.grid()` add labels and presentation details.

```python
months = ["Jan", "Feb", "Mar"]
sales = [1200, 1800, 1500]

plt.plot(months, sales, color="red", marker="o",
         linestyle="--", linewidth=2, markersize=8)
plt.title("Sales Analysis")
plt.xlabel("Month")
plt.ylabel("Sales")
plt.show()
```

`plt.figure(figsize=(width, height))` sets a chart size. `plt.subplot(rows, columns, position)` creates multiple chart areas in one figure, and `plt.tight_layout()` improves spacing.

```python
plt.figure(figsize=(10, 6))

plt.subplot(1, 2, 1)
plt.plot(months, sales)
plt.title("Line Graph")

plt.subplot(1, 2, 2)
plt.bar(months, sales)
plt.title("Bar Graph")

plt.tight_layout()
plt.show()
```

Histograms group values into bins. `bins` controls the number of buckets and `edgecolor="black"` adds borders:

```python
plt.hist(sales, bins=4, edgecolor="black")
```

A box plot summarizes quartiles and can show unusually distant values (outliers). The exact marker convention is handled by Matplotlib:

```python
ages = [25, 34, 30, 30, 45, 44, 56, 34, 65, 33, 34, 56]
plt.boxplot(ages)
plt.show()
```

For grouped bars, NumPy can calculate positions:

```python
import numpy as np

x = np.arange(len(months))
width = 0.25

plt.bar(x - width, sales_2024, width, label="2024")
plt.bar(x, sales_2025, width, label="2025")
plt.bar(x + width, sales_2026, width, label="2026")
plt.xticks(x, months)
plt.legend()
```

Use `plt.savefig("filename.png")` to save a figure and `plt.show()` to display it interactively. Project dashboards may use Matplotlib's non-interactive `Agg` backend so charts run in environments without windows.

# Project structure and medallion concepts

A P14-style project can use separate modules:

- `generate_data.py`: creates realistic or synthetic raw/landing data.
- `bronze.py`: ingests source files and preserves raw values plus audit/lineage columns.
- `silver.py`: casts, standardizes, deduplicates, validates, and quarantines records.
- `gold.py`: creates business-ready aggregates and KPIs.
- `pipeline.py`: re-exports or coordinates the modular Bronze/Silver/Gold functions.
- `run_pipeline.py`: provides the command-line entry point.
- `dashboard.py`: reads Gold tables and creates charts.
- `tests/`: verifies individual functions, data-quality rules, and the end-to-end pipeline.

## Landing, Bronze, Silver, quarantine, and Gold

- **Landing**: raw delivered data in source formats.
- **Bronze**: ingested raw data with normalized column names and audit fields such as `_source_file`, `_ingested_at`, and `_batch_id`.
- **Silver**: typed and cleaned data that passes project validation rules.
- **Quarantine**: records that fail one or more Silver rules, with an added reject reason.
- **Gold**: business-level tables/KPIs intended for reporting or dashboards.

Bronze should not immediately become the final trusted dataset. Silver validation and referential checks protect downstream Gold calculations.

## Shared project helpers

A `common/` package can centralize reusable code:

- `common/io.py`: discovers formats and reads CSV, TSV, PSV, JSON/JSONL, XML, Excel, and Parquet.
- `common/medallion.py`: defines layer paths and helpers for ingestion, casting, deduplication, Silver/Gold reads/writes, reports, and quarantine.
- `common/runner.py`: handles command-line arguments and orchestrates landing -> Bronze -> Silver -> Gold -> dashboard.
- `common/charts.py`: manages a non-interactive Matplotlib backend and saves chart files.
- `common/datagen.py`: provides shared synthetic-data and dirty-data generation helpers.

Centralizing these behaviors reduces duplicated I/O code across projects.

## `Layers` and paths

A dataclass can represent all project layer locations:

```python
layers = Layers(project_dir / "data", landing_dir=project_dir / "sample_data")
```

Properties on `Layers` can derive `landing`, `bronze`, `silver`, `quarantine`, `gold`, and `reports`. This makes layer code independent from a particular absolute path.

## Pandas transformations used in projects

Useful patterns include:

```python
df["platform"] = standardize(df["platform"], PLATFORM_MAP)
df["term"] = df["term"].astype("string").str.strip().str.lower()
df["hashtags"] = [extract_hashtags(value) for value in df["caption"]]
```

- `astype("string")` creates Pandas string values.
- `.str.strip()` removes surrounding whitespace.
- `.str.lower()` normalizes text.
- A list comprehension can apply a custom Python function row-by-row.

## Data validation and quarantine

A rule can be expressed as a Boolean Pandas Series:

```python
rules = {
    "has_id": df["id"].notna(),
    "positive_value": df["value"].notna() & (df["value"] > 0),
}
```

`&` combines Boolean masks element-by-element. `.notna()` finds non-null values. Data that fails rules can be written to quarantine with an added `_reject_reason`.

For cumulative metrics, a running maximum can help detect decreases:

```python
running_max = df.groupby("post_id")["views"].cummax()
valid = df["views"].isna() | (df["views"] >= running_max)
```

The P14 implementation sorts snapshots and checks all metrics, but the main idea is that later values in a monotonic cumulative series should not drop below the running maximum.

## Grouping and aggregation

Pandas `groupby()` implements grouped analytics:

```python
summary = df.groupby("post_type", as_index=False).agg(
    post_count=("post_id", "count"),
    avg_views=("views", "mean"),
)
```

The named aggregation syntax creates output columns. This is the Pandas equivalent of SQL `GROUP BY`.

## Parquet and CSV project outputs

Parquet is preferred for project/lakehouse layer storage because it is columnar and preserves typed data efficiently:

```python
df.to_parquet(path, index=False)
df = pd.read_parquet(path)
```

The shared P14 project stores layers in Parquet. The shared Gold publisher also writes CSV copies of Gold tables for easier BI-tool access/exchange. Project guidance should say "layer outputs are stored in Parquet (Gold also has CSV copies)" rather than "all project output can only be Parquet".

## Command-line project runner

`argparse.ArgumentParser` can expose pipeline options:

```console
python p14_social_media/run_pipeline.py --sample
python p14_social_media/run_pipeline.py --generate --target-mb 100
python p14_social_media/run_pipeline.py --sample --skip-charts
```

Common P14 options include `--sample`, `--generate`, `--target-mb`, and `--skip-charts`.

## Testing project modules

Pytest can test pure functions, individual layers, and the full pipeline:

- Unit tests call a function with small DataFrames or values.
- Golden tests compare sample-run counts, quarantine reasons, and known KPI values.
- End-to-end tests run generated data through Bronze, Silver, Gold, and dashboard.
- Parametrized tests run the same test logic with several inputs.

```python
@pytest.mark.parametrize(
    "text,expected",
    [("No hashtags", ""), ("#AI #ai", "#ai")],
)
def test_extract_hashtags(text, expected):
    assert extract_hashtags(text) == expected
```

Use `tmp_path` for isolated output directories so tests do not overwrite real project data.


