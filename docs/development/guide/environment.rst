.. _development.environment:


Creating a development environment
======================================

The following assumes that you 

    1) Have created a fork of staircase in your github account
    2) Have cloned your fork to your machine

If you’re *only* making changes to the rst documentation files you can skip to :ref:`development.documentation`.

The suggested development environment for staircase is achieved with a combination of uv, pre-commit and VS Code.

.. _development.environment_uv:

uv
********

    *"An extremely fast Python package and project manager, written in Rust."*  -- `uv docs <https://docs.astral.sh/uv/>`_

We use uv to manage the dependencies and virtual environment of the project, and to build the package.  It makes it easy to ensure consistent environments between multiple developers.

See the `installation instructions <https://docs.astral.sh/uv/getting-started/installation/>`_ for how to install uv.  It does not need Python to be installed, and will download a suitable version of Python if there isn't one.

Once uv is installed, navigate to the root of the staircase project in a terminal window and run::

    uv sync

uv will install the dependencies defined in *uv.lock*, and staircase itself, in a virtual environment in the *.venv* folder of the project.  The lock file ensures every developer is working with identical package versions.  Once the packages are installed you can run a command in the virtual environment by putting ``uv run`` in front of it, for example::

    uv run pytest tests

Alternatively, activate the virtual environment, and run commands without ``uv run``:

    *Unix and MacOS* : source .venv/bin/activate

    *Windows* : .venv\\Scripts\\activate

The *Makefile* in the root of the project has shortcuts for common tasks, such as ``make test``.

We share tips for working with uv in VS Code below.

.. _development.environment_precommit:

pre-commit
**********

Precommit is a pip-installable pre-commit hook manager.  Git hooks provide a way to trigger actions when certain git commands are executed and pre-commit hooks are those which are triggered the moment before a commit is created.  We use pre-commit hooks to enforce coding standards.

Note, if you are using uv, as suggested, then the pre-commit package will have been installed as a development dependency in your virtual environment.  If you are not using uv then installation instructions can be found at the `pre-commit docs <https://pre-commit.com/>`_.

Once the pre-commit package is installed, we use it to install some pre-commit hooks which are defined in *.pre-commit-config.yaml*.  To do this, navigate to the root of the staircase project in your terminal and run (from within your virtual environment)::

    pre-commit install

You can test the pre-commit functionality by running::

    pre-commit run --all-files

The pre-commit hooks currently used in staircase will are used to execute:

    - `black (code formatter) <https://black.readthedocs.io/en/stable/>`_
    - `flake8 (code linter) <https://flake8.pycqa.org/en/latest/>`_
    - `isort (imports formatter) <https://github.com/PyCQA/isort>`_

.. _development.environment_vscode:

Visual Studio Code
*******************

We all have our favourite IDE, and by all means you can use your favourite to work on staircase.  If you are on the fence, or have not used an full featured IDE then we recommend "VS Code", which ranked #1 in Stack Overflow's 2021 Developer Survey (being used by 70% of respondents).

VS Code is a free IDE produced by Microsoft which supports several languages including Python (and Jupyter Notebooks) and reStructuredText.  VS Code with Python provides many language support features including code completion, auto imports, code navigation, syntax highlighting, signature help.  Additionally there are many useful extensions that you can easily install from within VS Code to customise and extend the IDE.

VS Code usually finds the *.venv* folder created by uv by itself.  If it doesn't, choose it with the *Python: Select Interpreter* command.  See `Python environments in VS Code <https://code.visualstudio.com/docs/python/environments>`_ for more information, and `Linting <https://code.visualstudio.com/docs/python/linting>`_ and `Formatting <https://code.visualstudio.com/docs/python/formatting>`_ for setting up *flake8* and *black*.
