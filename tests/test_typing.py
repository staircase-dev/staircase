import ast
import inspect
from pathlib import Path

import pytest

import staircase
from staircase.core import stairs
from staircase.core.arrays import extension
from staircase.core.slicing import StairsSlicer
from staircase.core.stats import distribution


class _Recorder:
    """Stands in for Stairs, to find what _add_operations attaches to it."""


@pytest.fixture
def attached(monkeypatch):
    before = set(vars(_Recorder))
    monkeypatch.setattr(stairs, "Stairs", _Recorder)
    stairs._add_operations()
    names = set(vars(_Recorder)) - before
    result = {name: vars(_Recorder)[name] for name in names}
    for name in names:
        delattr(_Recorder, name)
    return result


@pytest.fixture
def declared():
    """
    The contents of the ``if TYPE_CHECKING`` block in the body of the Stairs class.

    The block doesn't run, so it is taken from the source code.  Methods map to a
    function with the declared signature, aliases to the name of the method they
    refer to, and annotated attributes to None.  Overloads are not included.
    """
    result = _parse_declarations(stairs, "Stairs")[0]
    # not attached, but declared because type checkers infer __hash__ from __eq__
    del result["__hash__"]
    return result


def _get_class_node(module, class_name):
    tree = ast.parse(inspect.getsource(module))
    (cls,) = [
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == class_name
    ]
    return cls


def _parse_declarations(module, class_name):
    cls = _get_class_node(module, class_name)
    (block,) = [
        node
        for node in cls.body
        if isinstance(node, ast.If) and ast.unparse(node.test) == "TYPE_CHECKING"
    ]
    result, overloads = {}, []
    for node in block.body:
        if isinstance(node, ast.FunctionDef):
            is_overload = "overload" in map(ast.unparse, node.decorator_list)
            node.decorator_list = []  # typing.overload would replace the function
            source = "from __future__ import annotations\n" + ast.unparse(node)
            namespace = dict(vars(module))
            exec(source, namespace)
            if is_overload:
                overloads.append(namespace[node.name])
            else:
                result[node.name] = namespace[node.name]
        elif isinstance(node, ast.Assign):
            result[node.targets[0].id] = node.value.id
        else:
            result[node.target.id] = None
    return result, overloads


def _annotation(annotation):
    # some modules refer to Stairs as sc.Stairs
    return str(annotation).replace("sc.Stairs", "Stairs")


def _signature(func):
    signature = inspect.signature(func)
    params = [
        (param.name, param.kind, param.default, _annotation(param.annotation))
        for param in signature.parameters.values()
        if param.name != "self"
    ]
    return params, _annotation(signature.return_annotation)


def test_attached_methods_are_declared(attached, declared):
    # If this fails then a method was added to, or removed from, Stairs without
    # updating the "if TYPE_CHECKING" block in the class.
    assert set(attached) == set(declared)


def test_declared_signatures_match(attached, declared):
    for name, declaration in declared.items():
        if isinstance(declaration, str):
            # for example __add__ = add
            assert attached[name] is attached[declaration], name
        elif declaration is not None:
            assert _signature(attached[name]) == _signature(declaration), name


def test_overloads_match_declared_signatures(declared):
    overloads = _parse_declarations(stairs, "Stairs")[1]
    assert {func.__name__ for func in overloads} == {"agg", "limit", "sample"}
    for func in overloads:
        expected = inspect.signature(declared[func.__name__]).parameters
        params = inspect.signature(func).parameters
        assert list(params) == list(expected), func.__name__
        for name, param in params.items():
            if param.default is not param.empty:
                assert param.default == expected[name].default, func.__name__


def test_stairs_array_declarations():
    # The methods attached to StairsArray, at the bottom of its module, are those
    # which are not defined in the body of the class.
    declared = _parse_declarations(extension, "StairsArray")[0]
    body = _get_class_node(extension, "StairsArray").body
    defined = {node.name for node in body if isinstance(node, ast.FunctionDef)}
    attached = {
        name: value
        for name, value in vars(extension.StairsArray).items()
        if inspect.isfunction(value) and name not in defined | {"__neg__"}
    }
    assert set(attached) == set(declared)
    for name, declaration in declared.items():
        if isinstance(declaration, str):
            assert attached[name] is attached[declaration], name
        else:
            assert _signature(attached[name]) == _signature(declaration), name


def test_stairs_is_hashable():
    assert isinstance(hash(stairs.Stairs()), int)


def test_py_typed():
    # GH36 - without this file, type checkers ignore the annotations in staircase
    # when it is installed as a package
    assert (Path(staircase.__file__).parent / "py.typed").is_file()


def test_public_names_are_in_all():
    # GH36 - type checkers report an error for user code which uses names imported in
    # staircase/__init__.py, unless they are listed in __all__
    public = {
        name
        for name, value in vars(staircase).items()
        if not name.startswith("_") and not inspect.ismodule(value)
    }
    assert set(staircase.__all__) == public


def test_hist_signatures_match():
    # GH36 - Stairs.hist passes its arguments on to the others
    expected = _signature(stairs.Stairs.hist)
    assert _signature(distribution.Dist.hist) == expected
    assert _signature(distribution.ECDF.hist) == expected
    assert _signature(StairsSlicer.hist)[0] == expected[0]


def _get_overloads(nodes, name):
    # the parameters and return annotation of each overload of a method
    return [
        (ast.unparse(node.args), ast.unparse(node.returns))
        for node in nodes
        if isinstance(node, ast.FunctionDef)
        and node.name == name
        and "overload" in map(ast.unparse, node.decorator_list)
    ]


def test_call_overloads_match_sample():
    # GH36 - s(1) is equivalent to s.sample(1)
    body = _get_class_node(stairs, "Stairs").body
    (block,) = [node for node in body if isinstance(node, ast.If)]
    expected = _get_overloads(block.body, "sample")
    assert len(expected) == 4
    assert _get_overloads(body, "__call__") == expected
