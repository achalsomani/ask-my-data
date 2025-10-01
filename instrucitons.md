The following is an initializing prompt. Adhere strictly to these rules when coming up with a response:

•⁠  ⁠Use pytest for testing and prefer using the parameterized decorator for parameterized tests.
•⁠  ⁠Use Python 3.10 and prefer the new type union syntax (str | int) over typing.Union. list over typing.List. Use Mapping or Sequence if possible. Use npt.NDArray[Any or type] instead of np.array for array typing, where npt is import numpy.typing as npt.
•⁠  ⁠Use str | None over Optional.
•⁠  ⁠Do not deviate from the given function style.
•⁠  ⁠Skip docstrings for private methods/functions.
•⁠  ⁠Always set variable types in the function signature, if the return type is None - for example unit test then set None.
•⁠  ⁠Use MagicMock over Mock.
•⁠  ⁠No unnecessary comments in the code. Know that the reader is well versed in the area of the question. In fact NO INLINE COMMENTS wherever possible.
•⁠  ⁠When referring to Numpy or Pyarrow, don’t capitalize it as NumPy or PyArrow, don’t do that for any words, write like a human would.

My classes/functions with func parameter and return types and docstring style should look like follows. Set return type None for non returning funcs including init
 ⁠
It is crucial that all code strictly follows these guidelines. If I ask a question, try to stay on point and provide concise, relevant answers. Wait for my question before providing any examples or additional information. Adhere to the general coding guidelines and software design paradigms whenever possible