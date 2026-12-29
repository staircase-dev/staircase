import ast
import inspect

import pytest

from staircase.core import stairs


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
    return _parse_declarations()[0]


def _parse_declarations():
    tree = ast.parse(inspect.getsource(stairs))
    (cls,) = [
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "Stairs"
    ]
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
            namespace = dict(vars(stairs))
            exec(source, namespace)
            if is_overload:
                overloads.append(namespace[node.name])
            else:
                result[node.name] = namespace[node.name]
        elif isinstance(node, ast.Assign):
            result[node.targets[0].id] = node.value.id
        else:
            result[node.target.id] = None
    # not attached, but declared because type checkers infer __hash__ from __eq__
    del result["__hash__"]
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
    overloads = _parse_declarations()[1]
    assert {func.__name__ for func in overloads} == {"agg", "limit", "sample"}
    for func in overloads:
        expected = inspect.signature(declared[func.__name__]).parameters
        params = inspect.signature(func).parameters
        assert list(params) == list(expected), func.__name__
        for name, param in params.items():
            if param.default is not param.empty:
                assert param.default == expected[name].default, func.__name__


def test_stairs_is_hashable():
    assert isinstance(hash(stairs.Stairs()), int)
