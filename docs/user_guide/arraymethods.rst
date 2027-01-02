.. _user_guide.arraymethods:


Array methods (and pandas Extension Array)
===========================================

There are plenty of binary operations in :mod:`staircase`.  These are ones which operate on two step functions to produce a result.  There are occasions however where we want to perform an operation on several step functions.  There is typically two cases that this arises:

1) We want to perform separate operations on multiple step functions, with a common parameter.  This could include sampling the collection of step functions with a common set of points, or plotting each step function in a collection to the same :class:`matplotlib.axes.Axes` instance.

2) We want to perform a single operation which acts upon a collection of step functions, such as creating an average step function, or calculating a co-variance matrix.

There are several ways of achieving this in :mod:`staircase`, all of which ultimately rely on :class:`staircase.StairsArray` - a pandas `Extension Array <https://pandas.pydata.org/docs/development/extending.html#extensionarray>`__ defined for holding :class:`staircase.Stairs` instances.  An `ExtensionDtype <https://pandas.pydata.org/docs/development/extending.html#extensiondtype>`__ and a custom Series accessor are also provided to bring the methods defined on :class:`staircase.StairsArray` to the domain of :class:`pandas.Series`.

A StairsArray can be defined by passing a collection of :class:`staircase.Stairs` instances to the constructor.

.. ipython:: python

    import staircase as sc

    df = sc.make_test_data(groups=["a", "b", "c"])
    a = sc.Stairs(df.query("group == 'a'"), "start", "end");
    b = sc.Stairs(df.query("group == 'b'"), "start", "end");
    c = sc.Stairs(df.query("group == 'c'"), "start", "end");

    sc.StairsArray([a,b,c])

We can alternatively create a pandas Series, with dtype "Stairs" like so

.. ipython:: python

    series_stairs = (
        df.groupby("group")[["start", "end"]]
        .apply(sc.Stairs, start="start", end="end")
        .astype("Stairs")
    )
    series_stairs

When a Series has the dtype "Stairs" (:class:`StairsDtype`) there are several methods defined on the Series which defer to the underlying :class:`StairsArray`:

+-------------------------------------+--------------------------------------+
| StairsArray method                  | Series method                        |
+=====================================+======================================+
| :meth:`staircase.StairsArray.sum`   | :meth:`pandas.Series.sum`            |
+-------------------------------------+--------------------------------------+
| :meth:`staircase.StairsArray.mean`  | :meth:`pandas.Series.mean`           |
+-------------------------------------+--------------------------------------+
| :meth:`staircase.StairsArray.median`| :meth:`pandas.Series.median`         |
+-------------------------------------+--------------------------------------+
| :meth:`staircase.StairsArray.min`   | :meth:`pandas.Series.min`            |
+-------------------------------------+--------------------------------------+
| :meth:`staircase.StairsArray.max`   | :meth:`pandas.Series.max`            |
+-------------------------------------+--------------------------------------+
| :meth:`staircase.StairsArray.agg`   | :meth:`pandas.Series.agg`            |
+-------------------------------------+--------------------------------------+

In addition to these the standard binary operators (:meth:`+ <staircase.StairsArray.add>`, :meth:`- <staircase.StairsArray.subtract>`, :meth:`* <staircase.StairsArray.multiply>`, :meth:`/ <staircase.StairsArray.divide>`, :meth:`> <staircase.StairsArray.gt>`, :meth:`>= <staircase.StairsArray.ge>`, :meth:`< <staircase.StairsArray.lt>`, :meth:`<= <staircase.StairsArray.le>`, :meth:`== <staircase.StairsArray.eq>`, :meth:`\!= <staircase.StairsArray.ne>`) are also defined for StairsArray and Series with "Stairs" dtype.  The second operand may be numerical, a :class:`staircase.Stairs` object, or an array-like collection of these.  The result is missing wherever either operand is missing.  When adding, subtracting, multiplying or dividing two Series, this includes labels which are only in one of them.

Missing values are ignored by the methods which combine step functions, such as :meth:`staircase.StairsArray.sum`, and when plotting.  A ``ValueError`` is raised if there are no step functions to combine.  The rows and columns corresponding to missing values are NaN in the results of the *sample*, *limit*, *corr* and *cov* methods.

.. warning::

    Use one of the methods above, or :func:`staircase.median`, to calculate the median of several step functions.  :func:`numpy.median` gives incorrect results, because it sorts the step functions.

Applying additional methods defined on StairsArray to a Series requires the use of the accessor, which is automatically registered with :mod:`pandas` when :mod:`staircase` is imported.

+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| StairsArray method                        | Series accessor method                                                                           |
+===========================================+==================================================================================================+
| :meth:`staircase.StairsArray.sample`      | :meth:`StairsAccessor.sample() <staircase.core.arrays.accessor.StairsAccessor.sample>`           |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| :meth:`staircase.StairsArray.limit`       | :meth:`StairsAccessor.limit() <staircase.core.arrays.accessor.StairsAccessor.limit>`             |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| :meth:`staircase.StairsArray.logical_or`  | :meth:`StairsAccessor.logical_or() <staircase.core.arrays.accessor.StairsAccessor.logical_or>`   |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| :meth:`staircase.StairsArray.logical_and` | :meth:`StairsAccessor.logical_and() <staircase.core.arrays.accessor.StairsAccessor.logical_and>` |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| :meth:`staircase.StairsArray.corr`        | :meth:`StairsAccessor.corr() <staircase.core.arrays.accessor.StairsAccessor.corr>`               |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| :meth:`staircase.StairsArray.cov`         | :meth:`StairsAccessor.cov() <staircase.core.arrays.accessor.StairsAccessor.cov>`                 |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+
| :meth:`staircase.StairsArray.plot`        | :meth:`StairsAccessor.plot() <staircase.core.arrays.accessor.StairsAccessor.plot>`               |
+-------------------------------------------+--------------------------------------------------------------------------------------------------+


For example, to sum together all the step functions in the Series we can use

.. ipython:: python

    series_stairs.sum()

The result is calculated with the performant method defined on StairsArray, which is faster than the default sum method provided by Series which applies a reduction using the :meth:`staircase.Stairs.__add__` method defined on the Stairs class.

Using the staircase Series accessor (StairsAccessor) - which is named :attr:`sc` is done like so

.. ipython:: python

    ax = series_stairs.sc.plot()
    @savefig user_guide_accessor_plot.png
    ax.legend();

Note that the underlying StairsArray can be extracted using :attr:`pandas.Series.values`:

.. ipython:: python

    series_stairs.values


The above functionality is also available as top level functions which operate on a variety of collections (containing Stairs objects) such as lists, dictionaries, numpy arrays etc.

- :func:`staircase.sum`
- :func:`staircase.mean`
- :func:`staircase.median`
- :func:`staircase.min`
- :func:`staircase.max`
- :func:`staircase.agg`
- :func:`staircase.sample`
- :func:`staircase.limit`
- :func:`staircase.logical_or`
- :func:`staircase.logical_and`
- :func:`staircase.corr`
- :func:`staircase.cov`
- :func:`staircase.plot`

Which of the three approaches taken (StairsArray, Series accessor, top level function) is a matter of taste and convenience.