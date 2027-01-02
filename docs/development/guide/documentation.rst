.. _development.documentation:


Contributing to the documentation
======================================

The documentation is written with `reStructuredText <https://docutils.sourceforge.io/rst.html>`_ and organised into files with *.rst* extensions.  This format can be turned into the html pages you are reading using `Sphinx <https://www.sphinx-doc.org/en/master/>`_.  See the `reStructuredText Primer <https://www.sphinx-doc.org/en/master/usage/restructuredtext/basics.html>`_ for an introduction on using this language.

Sphinx also generates documentation from the docstrings in the code.  Docstrings are specific to a particular function and should not be confused with *code comments*, which are written for the developer.  Although Sphinx can work with several docstring formats, the only format used in staircase is the *Numpy Docstring Format* (`see examples here <https://sphinxcontrib-napoleon.readthedocs.io/en/latest/example_numpy.html>`_).  In addition, the `pandas docstring guide <https://pandas.pydata.org/docs/development/contributing_docstring.html>`_ is a valuable resource.

Note that Sphinx will ignore producing documentation for functions whose name starts with an underscore.  The conventions behind underscores in Python names are summed up well by Dan Bader in his `blog <https://dbader.org/blog/meaning-of-underscores-in-python>`_.


Code and plotting examples are facilitated through either the `IPython directive <https://matplotlib.org/sampledoc/ipython_directive.html>`_ or the `plot directive <https://matplotlib.org/stable/api/sphinxext_plot_directive_api.html>`_.  Many examples of each can be found throughout staircase documentation.

Also note that while American English is used for function names, much of the documentation is written in British English.


Building the documentation locally
*********************************************

The packages needed to build the documentation are in the *docs* dependency group of the project, and are installed by uv (see :ref:`development.environment_uv`).  The notebooks in the documentation also need `pandoc <https://pandoc.org/installing.html>`_, which is not a Python package and must be installed separately.  To build the documentation, run the following in the root of the project::

    make docs

or, without *make*::

    uv run --group docs sphinx-build -b html docs docs/_build/html

to produce the static html documentation that you are currently reading.  The resulting output can be found in the *docs/_build/html* folder.  Sometimes Sphinx will utilise existing artifacts in the _build folder and you may not see the changes you expect.  To force a build from scratch, delete the *docs/_build* folder first.

Read the Docs builds the published documentation with the same packages, from *uv.lock*.
