.. _release_notes.versionthree:

==========================
What's new in version 3?
==========================

Version 3 of :mod:`staircase` builds on the :mod:`pandas` and :mod:`numpy` foundations laid in version 2.  The core API is the same, so most code written for version 2 will run without change.  The focus of this release is correctness, clearer errors, type annotations and compatibility with Pandas 3.

Version 3 fixes a large number of bugs, many of them found through extensive new testing of edge cases: undefined (null) values, step functions without step points, right-closed step functions, small and nullable integer dtypes, and dates with resolutions other than nanoseconds.  Some of these fixes change results, and some invalid inputs now raise errors where they were previously accepted, which is why this is a major release.  These backwards incompatible changes are described below.  The :ref:`changelog <release_notes.changelog>` lists every change.

In the following, *v2* is used to refer to staircase v2.*, and *v3* is used to refer to staircase v3.*.  The release notes for version 2 are available in the `version 2 documentation <https://www.staircase.dev/en/v2.8.0/release_notes/versiontwo.html>`_.


Requirements
-------------

- Python 3.11 or later is required.  Python 3.10 is no longer supported, and Python 3.15 is.
- Pandas 2 and Pandas 3 are both supported, as are Numpy 1 and Numpy 2.
- *pytz* and *typing-extensions* are no longer dependencies.  Pandas 2 still installs *pytz*, but Pandas 3 does not, so install it separately if your own code imports it.


Enhancements
-------------

Cumulative maximum and minimum
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
:meth:`staircase.Stairs.cummax` and :meth:`staircase.Stairs.cummin` give the cumulative maximum and minimum of a step function, analogous to :meth:`pandas.Series.cummax` and :meth:`pandas.Series.cummin`.


Comparing step functions with a tolerance
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
:meth:`staircase.Stairs.identical` has *rtol* and *atol* parameters for comparing the values of step functions with a tolerance, as in :func:`numpy.isclose`.


Type annotations
^^^^^^^^^^^^^^^^^
The constructor and methods of :class:`staircase.Stairs`, the functions which operate on arrays of step functions, such as :func:`staircase.sum`, :class:`staircase.StairsArray` and the ``sc`` accessor are all annotated.  Methods such as ``layer``, ``clip`` and ``mean`` are now visible to type checkers and editors, and staircase includes a *py.typed* file, so that type checkers such as mypy use the annotations when it is installed as a package.


Better integration with pandas
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Series and DataFrames with "Stairs" dtype work with many more pandas methods, for both Pandas 2 and Pandas 3.  These include :meth:`pandas.Series.describe`, :meth:`pandas.Series.value_counts`, :meth:`pandas.Series.unique`, :meth:`pandas.Series.info`, :meth:`pandas.Series.where`, :meth:`pandas.Series.fillna`, :meth:`pandas.DataFrame.sum` and :meth:`pandas.DataFrame.groupby`.  Missing values, such as None, ``pd.NA`` and ``np.nan``, are recognised in arrays of step functions, and are ignored when aggregating and plotting.


Strings as dates in *where*
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
String representations of timestamps can be used in the *where* parameter of every method of :class:`staircase.Stairs` which has it.  Previously some of these methods raised an error.


Backwards incompatible changes
-------------------------------

Errors instead of assertions
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Invalid arguments now raise ``ValueError`` or ``TypeError``, instead of ``AssertionError``.  This affects methods such as :meth:`staircase.Stairs.layer`, :meth:`staircase.Stairs.limit`, :meth:`staircase.Stairs.rolling_mean`, :meth:`staircase.Stairs.values_in_range`, :meth:`staircase.Stairs.cov`, :meth:`staircase.Stairs.corr`, :meth:`staircase.Stairs.plot`, :meth:`staircase.Stairs.mask`, :meth:`staircase.Stairs.where` and :meth:`staircase.Stairs.quantiles`.  Code which catches ``AssertionError`` should catch these instead.


Stricter validation in :meth:`staircase.Stairs.layer`
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
- *start* and *end* can no longer contain strings, which raise a ``TypeError``, where v2 warned and built a step function over the strings.  Strings are still accepted as column names when *frame* is given.  Convert strings with :class:`pandas.Timestamp` or :func:`pandas.to_datetime` first.
- *start* and *end* must be in the same domain (numeric, datetime or timedelta, tz-aware or tz-naive) as each other and as the step points of the step function, or a ``TypeError`` is raised.
- a vector *value* must have the same length as the longest of *start* and *end*, or a ``ValueError`` is raised.
- *value* cannot contain null values, or be a null scalar, which raise a ``ValueError``.
- a null scalar *start* or *end*, such as ``np.nan`` or ``pd.NaT``, is interpreted as negative or positive infinity, instead of creating a null step point.
- undefined parts of a step function, for example after :meth:`staircase.Stairs.clip` or :meth:`staircase.Stairs.mask`, stay undefined after layering, as when adding step functions.


Infinite bounds
^^^^^^^^^^^^^^^^
Infinite floats, such as ``np.inf``, used as bounds in :meth:`staircase.Stairs.clip`, :meth:`staircase.Stairs.mask`, :meth:`staircase.Stairs.where`, :meth:`staircase.Stairs.layer` and the *where* parameter of other methods, or as endpoints of slices, are now equivalent to None.  In v2 they added step points at infinity, so statistics such as the mean were NaN.


Statistics of undefined step functions
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
Statistics such as :meth:`staircase.Stairs.median`, :meth:`staircase.Stairs.std`, :meth:`staircase.Stairs.percentile`, :meth:`staircase.Stairs.hist` and :meth:`staircase.Stairs.describe` no longer raise an error for step functions which have no defined values between their first and last step points.  The result is NaN, as for :meth:`staircase.Stairs.mean`, or zero for *hist* and *ecdf*.


Operators
^^^^^^^^^^
- operators of :class:`staircase.Stairs` where the other operand is an array, such as ``stairs + array``, give an array, or a Series if the other operand is a Series.
- ``==`` and ``!=`` give False and True for operands of unrelated types, such as strings and None, instead of raising an error.  Other operators raise a clearer ``TypeError`` for operands which are not supported.
- operators of :class:`staircase.StairsArray` accept lists, tuples, numpy arrays, :class:`pandas.Series` and :class:`pandas.Index`.  The result is missing wherever either operand is, including where a number is ``np.nan``, which in v2 gave a step function which is undefined everywhere.


Closed values
^^^^^^^^^^^^^^
A step function without step points no longer decides the *closed* value of a result.  Aggregating step functions, for example with :func:`staircase.sum`, raises a ``ClosedMismatchError`` if step functions with step points have different *closed* values, as the operators do.  Comparing, masking and shifting right-closed step functions keeps the result right-closed.


Other changes
^^^^^^^^^^^^^^
- the *side* parameter of :meth:`staircase.Stairs.limit` defaults to "right", as documented, and is no longer required.
- :meth:`staircase.Stairs.cov` and :meth:`staircase.Stairs.corr` use the first and last step points of either step function for bounds which are not given in *where*, which corrects results such as correlations greater than 1.  :func:`staircase.cov` and :func:`staircase.corr` use the same interval for every pair of step functions.
- :meth:`staircase.Stairs.hist` raises a ``ValueError`` if *stat* is "density" and *bins* has infinite edges.
- assigning a scalar which is neither a :class:`staircase.Stairs` instance nor missing to an element of a :class:`staircase.StairsArray` raises a ``TypeError``, instead of being ignored.
- aggregations which are not supported for "Stairs" dtype, such as :meth:`pandas.Series.std`, raise a ``TypeError`` which names the operation, instead of a ``KeyError``.
- step functions in a Series are duplicates, for methods such as :meth:`pandas.Series.unique`, if they are identical, as defined by :meth:`staircase.Stairs.identical`, and have the same *closed* value or no step points.
