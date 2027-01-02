.. _release_notes.changelog:


=========
Changelog
=========

UNRELEASED

Please list new changes above this comment

**v3.0.0 2027-01-02**

- **API change:** :meth:`staircase.Stairs.layer` now raises a ``TypeError`` if *start* or *end* contain strings, instead of warning and building a step function over the strings.  Strings are still accepted as column names when *frame* is given.  Convert strings with :class:`pandas.Timestamp` or :func:`pandas.to_datetime` first (#GH47)
- support for Python 3.15 added (#GH189)
- support for Python 3.10 removed (#GH189)
- *pytz* and *typing-extensions* are no longer dependencies, because staircase does not use them.  Pandas 2 still installs *pytz*, but Pandas 3 does not, so install it separately if your own code imports it (#GH290)
- the development environment and the packages on PyPI are managed and built with *uv*, instead of *Poetry* (#GH291)
- project metadata in *pyproject.toml* migrated to the PEP 621 format (#GH190)
- removed Pandas4Warning deprecation warnings raised with Pandas 3.1, relating to ``.values`` on timezone-aware data and ``Series.drop(inplace=True)`` (#GH188)
- added :meth:`staircase.Stairs.cummax` and :meth:`staircase.Stairs.cummin` for the cumulative maximum and minimum of a step function (#GH89, #GH90)
- added *rtol* and *atol* parameters to :meth:`staircase.Stairs.identical` for comparing step function values with a tolerance (#GH157)
- string representations of timestamps can be used in the *where* parameter of all methods of :class:`staircase.Stairs` which have it.  Previously some of these raised an error (#GH209)
- the operators of :class:`staircase.StairsArray`, and the equivalent methods such as :meth:`staircase.StairsArray.add`, now accept lists, tuples, numpy arrays, :class:`pandas.Series` and :class:`pandas.Index`, as documented.  The result of an operator is a Series if the other operand is a Series (#GH214)
- :meth:`pandas.Series.sum`, and other aggregations of Series with "Stairs" dtype, use the *skipna* and *min_count* parameters, which were previously ignored (#GH221)
- :func:`staircase.cov` and :func:`staircase.corr`, and the corresponding methods of :class:`staircase.StairsArray` and the ``sc`` accessor, use the same interval for every pair of step functions if bounds are not given in *where* (#GH268)
- the *side* parameter of :meth:`staircase.Stairs.limit` now defaults to "right", as documented, and is no longer required (#GH204)
- methods of :class:`staircase.Stairs` such as ``layer``, ``clip`` and ``mean`` are now visible to type checkers and editors (#GH36)
- type annotations added to the methods and constructor of :class:`staircase.Stairs` (#GH36)
- type annotations added to the functions which operate on arrays of step functions, such as :func:`staircase.sum`, and to :class:`staircase.StairsArray`, the ``sc`` accessor and :meth:`staircase.Stairs.plot` (#GH36)
- type annotations added to the objects returned by *Stairs.dist*, :attr:`staircase.Stairs.ecdf`, :attr:`staircase.Stairs.percentile`, :attr:`staircase.Stairs.fractile` and :meth:`staircase.Stairs.slice` (#GH36)
- evaluating a step function by calling it, such as ``s(1)``, has the same type annotations as :meth:`staircase.Stairs.sample`, and type checkers accept a bool variable for the *include_index* parameter of :meth:`staircase.Stairs.sample` and :meth:`staircase.Stairs.limit` (#GH36)
- added a *py.typed* file, so that type checkers such as mypy use the type annotations when staircase is installed as a package (#GH36)
- :meth:`staircase.Stairs.layer` raises a ``TypeError`` naming both domains if *start* or *end* are not in the same domain (numeric, datetime or timedelta, tz-aware or tz-naive) as each other or as the step points of the step function (#GH47)
- :meth:`staircase.Stairs.layer` raises a ``ValueError`` if *value* is a vector whose length does not match the longest of *start* and *end* (#GH47)
- :meth:`staircase.Stairs.layer` raises a ``ValueError``, instead of an ``AssertionError``, if *value* contains null values, and also raises a ``ValueError`` for a null scalar *value*, which previously made the step function null beyond *end* (#GH47)
- invalid arguments to :meth:`staircase.Stairs.limit`, :meth:`staircase.Stairs.rolling_mean`, :meth:`staircase.Stairs.values_in_range`, :meth:`staircase.Stairs.cov`, :meth:`staircase.Stairs.corr`, :meth:`staircase.Stairs.plot`, :meth:`staircase.Stairs.mask`, :meth:`staircase.Stairs.where` and :meth:`staircase.Stairs.quantiles` now raise ``ValueError`` or ``TypeError`` instead of ``AssertionError`` (#GH62)
- assigning a scalar which is not a :class:`staircase.Stairs` instance or missing to an element of a :class:`staircase.StairsArray` raises a ``TypeError``, instead of being ignored (#GH219)
- operators and equivalent methods of :class:`staircase.Stairs`, such as :meth:`staircase.Stairs.add`, raise a clearer ``TypeError`` for operands which are not supported.  The exceptions are ``==`` and ``!=``, which now give False and True, instead of raising an error, for unrelated types such as strings and None (#GH223)
- :meth:`staircase.Stairs.hist` raises a ``ValueError`` if *stat* = "density" and *bins* has infinite edges, where it previously gave NaN or zero for each bin, or raised an ``OverflowError`` if the domain is dates (#GH283)
- corrected the :meth:`staircase.Stairs.layer` docstring, which said that *start* and *end* are broadcast to the same length, when the shorter is padded with nulls (#GH47)
- bugfix for :meth:`staircase.Stairs.layer` where layering which cancels out all step changes could result in incorrect values and redundant step points (#GH187)
- bugfix for :meth:`staircase.Stairs.layer` where a null scalar *start* or *end* (e.g. ``np.nan`` or ``pd.NaT``) created a null step point, instead of being interpreted as negative or positive infinity (#GH47)
- bugfix for :meth:`staircase.Stairs.layer` where layering vectors of tz-aware timestamps onto a step function with a different timezone resulted in an object dtype index (#GH47)
- bugfix for :meth:`staircase.Stairs.layer` giving incorrect values if part of the step function is undefined, for example after :meth:`staircase.Stairs.clip` or :meth:`staircase.Stairs.mask`.  Undefined parts now stay undefined, as when adding step functions.  This also affected :meth:`staircase.StairsSlicer.resample` (#GH253)
- bugfix for :meth:`staircase.Stairs.layer`, :meth:`staircase.Stairs.clip` and methods which use them, such as :meth:`staircase.Stairs.slice` and :meth:`staircase.Stairs.where`, which could raise an error with Pandas 3 for fractional points if the step points are integers, fractional values if the step function values are integers, or timestamps with a finer resolution than the step points (#GH215)
- bugfix for infinite floats, such as ``np.inf``, used as bounds in :meth:`staircase.Stairs.clip`, :meth:`staircase.Stairs.mask`, :meth:`staircase.Stairs.where`, :meth:`staircase.Stairs.layer` and the *where* parameter of other methods, or as endpoints of slices.  These added step points at infinity, so statistics such as the mean were NaN.  They are now equivalent to None (#GH259)
- bugfix for :meth:`staircase.Stairs.mask` with a tuple, which raised a ``ClosedMismatchError`` for right-closed step functions, or gave a left-closed result if they have no step points (#GH236)
- bugfix for :meth:`staircase.Stairs.shift` for step functions without step points, and :meth:`staircase.Stairs.mask` and :meth:`staircase.Stairs.where` where the result is undefined everywhere, which gave a left-closed result for right-closed step functions.  Layering onto the result could give incorrect values at the step points (#GH239)
- bugfix for :meth:`staircase.Stairs.mean` raising an error with Pandas 3.1, instead of falling back to an overflow-safe calculation (#GH186)
- bugfix for :meth:`staircase.Stairs.describe` where the mean, std, min and max entries were bound methods, instead of the calculated values (#GH205)
- bugfix for :meth:`staircase.Stairs.limit` with *include_index=True*, and :func:`staircase.limit`, which raised a ``TypeError`` for a single point, and gave incorrect results for step functions without step points (#GH204)
- bugfix for :meth:`staircase.Stairs.integral` returning None, instead of raising an ``OverflowError``, if it or :meth:`staircase.Stairs.mean` had been called before (#GH208)
- bugfix for :meth:`staircase.Stairs.integral` and :meth:`staircase.Stairs.mean` giving incorrect results when the sum of integer areas or durations exceeds the 64-bit integer range.  If the integral does not fit in the NumPy integer type, it is returned as an exact Python ``int`` (#GH306)
- bugfix for :meth:`staircase.Stairs.sample` and :meth:`staircase.Stairs.limit` raising ``StopIteration`` if *x* is empty (#GH209)
- bugfix for :meth:`staircase.Stairs.cov` and :meth:`staircase.Stairs.corr` raising a ``TypeError`` if *lag* is None, which is documented as equivalent to 0 (#GH209)
- bugfix for :meth:`staircase.Stairs.median`, :meth:`staircase.Stairs.mode`, :meth:`staircase.Stairs.std`, :meth:`staircase.Stairs.var`, :meth:`staircase.Stairs.percentile`, :meth:`staircase.Stairs.fractile`, :meth:`staircase.Stairs.quantiles`, :meth:`staircase.Stairs.hist`, :meth:`staircase.Stairs.ecdf`, :meth:`staircase.Stairs.describe` and :meth:`staircase.Stairs.corr`, and the equivalent methods of slices, raising an error for step functions which have no defined values between their first and last step points.  The result is now NaN, as for :meth:`staircase.Stairs.mean`, or zero for *hist* and *ecdf*.  Zeros in the *hist* result of slices with a date domain are no longer timedeltas if *stat* is "density" or "probability" (#GH241)
- bugfix for :attr:`staircase.Stairs.percentile` and :attr:`staircase.Stairs.fractile` raising a ``TypeError`` with *include_index=True*, e.g. ``stairs.percentile([25, 50], include_index=True)`` (#GH242)
- bugfix for :meth:`staircase.Stairs.hist` with *stat* = "density" giving NaN, and a ``RuntimeWarning``, if none of the values are in the bins.  The result is now zero for each bin, as for the other values of *stat* (#GH273)
- bugfix for :meth:`staircase.Stairs.cov` and :meth:`staircase.Stairs.corr` where bounds which are not given in *where* resulted in incorrect values, such as correlations greater than 1.  These bounds are now the first and last step points of either step function (#GH268)
- bugfix for :meth:`staircase.Stairs.cov` and :meth:`staircase.Stairs.corr` with a negative *lag* and *clip* = "pre", which used the wrong interval (#GH268)
- bugfix for :func:`staircase.sample`, and the equivalent accessor and array methods, giving the limit from the right at the step points of :attr:`staircase.Stairs.percentile` and :attr:`staircase.Stairs.fractile`, instead of the average of the limits from the left and the right.  :meth:`staircase.Stairs.copy` now returns the same class, so copies of these also give the average, and a copy of :attr:`staircase.Stairs.ecdf` gives the same *hist* result (#GH247)
- bugfix for :meth:`staircase.StairsSlicer.resample` raising a ``ValueError`` if the step function is undefined everywhere on a slice, which is now undefined in the result, and replacing the values between slices with 0, which now do not change (#GH255)
- bugfix for :meth:`staircase.StairsSlicer.max` and :meth:`staircase.StairsSlicer.min` giving NaN if a slice includes an endpoint where the step function is undefined, even if it is defined on the rest of the slice, for example at the end of the data with right-closed slices.  This also affected :meth:`staircase.StairsSlicer.resample` (#GH257)
- bugfix for :meth:`staircase.Stairs.slice` raising an ``UnboundLocalError``, instead of a clear ``TypeError``, if *cuts* is not a sequence, for example a number (#GH278)
- bugfix for the operators of :class:`staircase.Stairs` where the other operand is an array, e.g. ``stairs + array``, which raised an error, or gave a single step function which is undefined everywhere for ``stairs / array``.  The result is now an array, or a Series if the other operand is a Series (#GH223)
- bugfix for the relational operators of :class:`staircase.Stairs`, such as ``>`` and ``==``, and the equivalent methods, using *closed* of the left operand even if it has no step points and the right operand does, which could give incorrect values at the step points (#GH235)
- bugfix for the operators and equivalent methods of :class:`staircase.StairsArray`, which returned a ``ValueError``, instead of raising it, for arrays with different lengths, and gave a numpy array, or ``NotImplemented``, for numpy scalars such as ``np.int64(1)`` (#GH214)
- bugfix for the operators of :class:`staircase.StairsArray`, and the equivalent methods, raising an error for missing values, including those from Series whose indexes do not match.  The result is now missing wherever either operand is, including where a number is ``np.nan``, which previously gave a step function which is undefined everywhere (#GH219)
- bugfix for :meth:`staircase.StairsArray.isna`, and pandas methods such as :meth:`pandas.Series.isna`, not recognising ``pd.NA`` and ``np.nan`` as missing (#GH219)
- bugfix for the methods of :class:`staircase.StairsArray`, the ``sc`` accessor, and functions such as :func:`staircase.sum`, raising an error for missing values.  These are now ignored when aggregating and plotting, and give NaN when sampling or calculating covariance and correlation (#GH221)
- bugfix for assigning several elements of a :class:`staircase.StairsArray`, or Series with "Stairs" dtype, e.g. ``array[0:2] = [stairs1, stairs2]``, which was ignored or raised an error.  This also affected pandas methods such as :meth:`pandas.Series.where`, :meth:`pandas.Series.mask` and :meth:`pandas.Series.fillna`, which could give incorrect results (#GH225)
- bugfix for :meth:`staircase.StairsArray.sum` and the other aggregations of arrays and Series of step functions, including functions such as :func:`staircase.sum`, raising a ``ValueError`` if none of the step functions have step points (#GH226)
- bugfix for :meth:`staircase.StairsArray.sum` and the other aggregations of arrays and Series of step functions, including functions such as :func:`staircase.sum`, using *closed* of the first step function even if it has no step points, which could give incorrect values at the step points.  A ``ClosedMismatchError`` is now raised if step functions with step points have different *closed* values, as for the operators (#GH230)
- bugfix for :func:`staircase.logical_or` and :func:`staircase.logical_and`, and :func:`staircase.agg` with a function which returns booleans, and the equivalent methods, where the initial value of the result was an array or a boolean, instead of a number.  Arithmetic with the result could be incorrect or raise an error (#GH231)
- bugfix for :meth:`pandas.Series.info` and :meth:`pandas.Series.memory_usage` raising an ``AttributeError`` for Series with "Stairs" dtype (#GH214)
- bugfix for :meth:`pandas.DataFrame.sum`, and the mean, median, min, max and agg methods, raising an ``AttributeError`` with Pandas 3 for columns with "Stairs" dtype.  With Pandas 2 the result now has "Stairs" dtype, instead of object, if all columns do (#GH227)
- bugfix for aggregations which are not supported for "Stairs" dtype, such as :meth:`pandas.Series.std` and :meth:`pandas.DataFrame.prod`, raising a ``KeyError``, instead of a ``TypeError`` which names the operation (#GH243)
- bugfix for :meth:`pandas.Series.describe`, :meth:`pandas.DataFrame.describe` and :meth:`pandas.Series.value_counts` raising an ``AttributeError`` with Pandas 2 for "Stairs" dtype.  With both Pandas 2 and 3, ``value_counts(dropna=False)`` counts all missing values together, whether they are None, ``pd.NA`` or ``np.nan`` (#GH249)
- bugfix for Pandas methods which look for duplicates, such as :meth:`pandas.Series.unique`, :meth:`pandas.Series.duplicated`, :meth:`pandas.Series.value_counts`, :meth:`pandas.Series.isin`, :meth:`pandas.DataFrame.groupby` and :meth:`pandas.DataFrame.merge`, only finding some of the identical step functions with "Stairs" dtype.  Step functions are now duplicates if they are identical, as defined by :meth:`staircase.Stairs.identical`, and have the same *closed* value or no step points (#GH251)
- bugfix for numpy functions such as :func:`numpy.max`, :func:`numpy.min`, :func:`numpy.sum` and :func:`numpy.mean` raising a ``TypeError`` with a :class:`staircase.StairsArray` (#GH271)
- bugfix for :meth:`staircase.Stairs.layer`, and the constructor of :class:`staircase.Stairs`, giving incorrect values if *value* has an unsigned integer dtype, such as "uint8", or a small signed one, such as "int8", because of integer overflow.  Vectors of booleans can also be used for *value*, where they previously raised a ``TypeError``, and are equivalent to 1 and 0 (#GH261)
- bugfix for :meth:`staircase.Stairs.from_values` where *values* with a nullable dtype, such as "Int64", gave incorrect results when comparing, clipping and inverting, and where small integer dtypes, such as "uint8", and booleans, gave incorrect results in later calculations (#GH263)
- bugfix for integer overflow with numpy scalars, such as ``np.uint8(200)``, used as *initial_value*, as an operand, or in :meth:`staircase.Stairs.fillna` (#GH263)
- bugfix for step points with a small integer dtype, such as "uint8", which could give incorrect step points, or raise an ``OverflowError``, in later calculations such as :meth:`staircase.Stairs.shift` and adding step functions, and for step points with a nullable dtype, such as "Int64", which raised an error when comparing, masking and filling (#GH265)
- bugfix for integer overflow with numpy scalars, such as ``np.uint8(100)``, used as *lag* in :meth:`staircase.Stairs.cov` and :meth:`staircase.Stairs.corr`, or as *window* or *where* in :meth:`staircase.Stairs.rolling_mean` (#GH265)
- bugfix for :meth:`staircase.Stairs.from_values`, which did not convert negative infinity in *values* to NaN, raised a ``ValueError`` if *initial_value* is a numpy boolean, and with Pandas 2 gave a step function which changed if *values* was changed afterwards (#GH265)
- bugfix for step functions whose first and last step points are more than 292 years apart, with a resolution of nanoseconds, where :meth:`staircase.Stairs.mean` raised an ``AssertionError``, and statistics such as :meth:`staircase.Stairs.value_sums`, :meth:`staircase.Stairs.integral`, :meth:`staircase.Stairs.std` and :meth:`staircase.Stairs.corr` raised an error or were incorrect (#GH267)
- bugfix for combining step functions with Pandas 2, for example with ``+``, where the result could have incorrect dates or timedeltas as step points, or raise an error, if the step points of both have a frequency, such as from :func:`pandas.date_range`, and a resolution other than nanoseconds.  With Pandas 2.0 and 2.1, methods such as :meth:`staircase.Stairs.corr` could also raise an error for timezone-aware dates with different resolutions (#GH294)
- bugfix for :meth:`staircase.Stairs.identical` with Pandas 2, which returned False for equal step functions whose dates or timedeltas have different resolutions, and converted integer step points of *other* to floats.  Methods which look for duplicates, such as :meth:`pandas.Series.unique` with "Stairs" dtype, now also treat such step functions as equal with Pandas 2 (#GH296)
- bugfix for dates and timedeltas which are too far apart for nanoseconds, if only some of them have a resolution of nanoseconds.  :meth:`staircase.Stairs.sample`, :meth:`staircase.Stairs.limit` and :meth:`staircase.Stairs.clip` could give incorrect results, or raise an error.  Aggregating, for example with :func:`staircase.sum`, could give incorrect step points, and now raises ``OutOfBoundsDatetime`` or ``OutOfBoundsTimedelta``, as ``+`` does (#GH299)
- bugfix for :meth:`staircase.Stairs.identical` with *rtol* or *atol* raising ``OutOfBoundsDatetime`` or ``OutOfBoundsTimedelta`` if the step points of one step function have a resolution of nanoseconds, and those of the other are out of bounds for nanoseconds (#GH301)
- bugfix for :meth:`staircase.Stairs.plot` raising a ``TypeError`` if *color* is given, and ignoring *linewidth*, for step functions without step points.  These are now drawn with a default *linewidth* of 1, as for other step functions (#GH277)
- bugfix for :meth:`staircase.Stairs.plot` raising a ``TypeError`` if *arrow_kwargs* contains "color" or "linewidth", which now override those of the step function (#GH281)
- bugfix for :meth:`staircase.Stairs.plot` with *lw*, matplotlib's short name for *linewidth*, which raised a ``TypeError`` with *style* = "step", and did not apply to the arrows (#GH284)
- bugfix for :meth:`staircase.Stairs.plot` with *c*, matplotlib's short name for *color*, which was ignored for the arrows of step functions without step points, and raised an ``AttributeError`` with *style* = "hlines" (#GH288)

Please list new changes above this comment

**v2.8.0 2026-06-07**

- support for Pandas 3 added
- support for Python 3.14 added
- support for Python 3.9 removed


**v2.7.0 2025-01-01**

- support for Numpy 2 added
- support for Python 3.13 added
- support for Python 3.8 removed


**v2.6.0 2024-06-24**

- support for Python 3.12 added
- support for Python 3.7 removed


**v2.5.2 2023-07-04**

- support for Python 3.11


**v2.5.1 2023-04-25**

- compatible with Pandas 2.0
- added type hints (#GH36)
- `mypy` added to development environment

Contributors: @PabloRuizCuevas


**v2.5.0 2022-10-19**

- dropped support for Python 3.6
- bugfix for :func:`staircase.make_test_data` which failed with numpy < 1.17 (#GH80)
- bugfix for staircase Series accessor causing errors during inspection of Series instances (#GH158)


**v2.4.2 2022-05-13**

- bugfix for using :meth:`staircase.Stairs.from_values` with timezone aware DatetimeIndex on `values` argument  (#GH145)


**v2.4.1 2022-05-09**

- bugfix for empty Series warning generated by pandas when `start` or `end` arguments for :meth:`staircase.Stairs.layer` are `None` or empty list  (#GH143)


**v2.4.0 2022-05-02**

- warnings generated if using :meth:`staircase.Stairs.layer` with non-standard argument types (#GH132)
- :meth:`staircase.Stairs.fillna` can be used with :class:`staircase.Stairs` argument (#GH82)
- string representations of timestamps can be used as arguments to :meth:`staircase.Stairs.clip`, :meth:`staircase.Stairs.mask` and :meth:`staircase.Stairs.where` (#GH49)


**v2.3.0 2021-12-21**

- added :meth:`staircase.StairsArray.ge`
- added :meth:`staircase.StairsArray.gt`
- added :meth:`staircase.StairsArray.le`
- added :meth:`staircase.StairsArray.lt`
- added :meth:`staircase.StairsArray.eq`
- added :meth:`staircase.StairsArray.ne`
- added :meth:`staircase.StairsArray.negate`
- added :meth:`staircase.StairsArray.add` and :meth:`staircase.StairsArray.radd`
- added :meth:`staircase.StairsArray.subtract` and :meth:`staircase.StairsArray.rsubtract`
- added :meth:`staircase.StairsArray.multiply` and :meth:`staircase.StairsArray.rmultiply`
- added :meth:`staircase.StairsArray.divide` and :meth:`staircase.StairsArray.rdivide`


**v2.2.0 2021-11-27**

- added :class:`staircase.StairsArray` (pandas Extension Array for :class:`staircase.Stairs` objects)
- added StairsDtype (pandas ExtensionDtype)
- added :class:`StairsAccessor <staircase.core.arrays.accessor.StairsAccessor>` (pandas Series custom accessor)
- added :func:`staircase.logical_or`
- added :func:`staircase.logical_and`
- added :func:`staircase.plot`


**v2.1.1 2021-11-02**

- bugfix for :meth:`staircase.Stairs.plot` when `style="hlines"` and package numexpr installed (from pandas issue #GH34251) (#GH124)


**v2.1.0 2021-10-29**

- added support for :class:`pandas.Timedelta`, :class:`datetime.timedelta` and :class:`numpy.timedelta64`
- added :meth:`staircase.Stairs.from_values` (#GH88)

Contributors: @mesejo (Daniel Mesejo-León)


**v2.0.4 2021-10-12**

- bugfix for array aggregation where array contains a constant value step function over non-float domain (#GH119)


**v2.0.3 2021-10-07**

- bugfix for closed attribute not preserved by addition or subtraction of Stairs when closed=="right" (#GH115)
- bugfix for staircase.core.arrays.aggregation incorrect when collection of Stairs have closed=="right" (#GH117)


**v2.0.2 2021-10-03**

- bugfix for layer function when using pandas Series with different index (#GH112)


**v2.0.1 2021-09-13**

- bugfix for incorrect closed parameter not being produced by operations with right-closed step functions (#GH95)
- bugfix for slicing with non-fixed frequency period index (#GH108)
- bugfix for Stairs binary operations with np.nan reporting incorrect number of step changes (#GH109)
- throw `ClosedMismatchError` on binary operations with different `closed` values (#GH96)

Contributors: @amagee (Andrew Magee)


**v2.0.0 2021-08-25**

- see `What's new in Version 2 <https://www.staircase.dev/en/v2.8.0/release_notes/versiontwo.html>`_


**v1.6.6 2021-07-06**

- workaround for groupby bug in pandas 1.3.0 (GH42395)


**v1.6.5 2021-06-14**

- bugfix for :meth:`staircase.Stairs.mode`


**v1.6.4 2021-03-16**

- bugfix for broken functionality for multiplication, or division, of staircase.Stairs with a number


**v1.6.3 2021-02-26**

- bugfix for missing *lower_how* and *upper_how* parameters in :meth:`staircase.Stairs.resample`
- renamed Stairs._values to avoid error when performing Series.groupby.sum in pandas>=1.2


**v1.6.2 2020-01-13**

- efficiency improvement for :meth:`staircase.Stairs.multiply`


**v1.6.1 2020-12-30**

- bugfix for :meth:`staircase.Stairs.plot` when using datetimes and step function has no step changes


**v1.6.0 2020-11-10**

- support for `timezones` added
- bugfix for :func:`staircase.sample` when *points* == None (-inf is no longer included)
- bugfix for :func:`staircase.aggregate` where Stairs objects have non-zero value at -inf


**v1.5.2 2020-10-20**

- bugfix for :meth:`staircase.Stairs.layer` when None appears in vector parameters start and end


**v1.5.1 2020-10-15**

- removed dependency on 'private' methods in sortedcontainers
- increased upper limit for version dependency on sortedcontainers


**v1.5.0 2020-10-12**

- fixed typo in diff docstring
- extended :meth:`staircase.Stairs.values_in_range` to allow specification of how endpoints of domain should be evaluated
- extended :meth:`staircase.Stairs.min` to allow specification of how endpoints of domain should be evaluated
- extended :meth:`staircase.Stairs.max` to allow specification of how endpoints of domain should be evaluated
- extended :meth:`staircase.Stairs.sample` to allow specification of how endpoints of domain should be evaluated
- extended :meth:`staircase.Stairs.resample` to allow specification of how endpoints of domain should be evaluated
- added :meth:`staircase.Stairs.rolling_mean`
- added example usage of rolling_mean to Queue Analysis tutorial


**v1.4.0 2020-10-05**

- extended :meth:`staircase.Stairs.corr` to facilitate cross-correlation and autocorrelation
- extended :meth:`staircase.Stairs.cov` to facilitate cross-covariance and autocovariance


**v1.3.0 2020-10-01**

- added :meth:`staircase.Stairs.describe`
- added :meth:`staircase.Stairs.var` (variance)
- added :meth:`staircase.Stairs.std` (standard deviation)
- added :meth:`staircase.Stairs.corr` (correlation)
- added :meth:`staircase.Stairs.cov` (covariance)
- added :func:`staircase.cov` (pairwise covariance matrix)
- added :func:`staircase.corr` (pairwise correlation matrix)


**v1.2.0 2020-09-23**

- added :meth:`staircase.Stairs.hist`
- added :meth:`staircase.Stairs.ecdf_stairs`
- added :func:`staircase.hist_from_ecdf`
- added :func:`staircase.make_test_data`
- :meth:`staircase.Stairs.percentile_Stairs` pending deprecation in favour of :meth:`staircase.Stairs.percentile_stairs`


**v1.1.1 2020-09-22**

- bugfix for :meth:`staircase.Stairs.sample` when parameter x = float("-inf")


**v1.1.0 2020-09-15**

- added :meth:`staircase.Stairs.shift`
- added :meth:`staircase.Stairs.diff`


**v1.0.3 2020-09-08**

- *deep* parameter added to :meth:`staircase.Stairs.copy` method for pandas compatability


**v1.0.[1|2] 2020-09-02**

- bugfix with Pandas 1.1.x where SortedSet cannot be used as basis for Series or DataFrame


**v1.0.0 2020-09-01**

- updated documentation to include :ref:`A note on interval endpoints<user_guide.interval_endpoints>`
- parameter *start* in :meth:`staircase.Stairs.layer` made optional to make method symmetric with respect to time
- removed *staircase.Stairs.evaluate* method (superseded by :meth:`staircase.Stairs.sample`)
