"""Read-only Python review for a small set of reproducible correctness defects."""
import ast
import re

EXAMPLE={"code":"def labels():\n    return {'active': 'Active', 'active': 'Archived'}"}

def solve(code):
    code=re.sub(r"^```(?:python|py)?\n(.*)\n```$",r"\1",code.strip(),flags=re.S)
    if len(code)>12000 or code.count("\n")>350 or not re.search(r"(?m)^\s*(?:async )?(?:def |class |for |if |[a-zA-Z_]\w* *=)",code):
        raise ValueError("Supply a short Python function, class or assignment")
    try:
        tree=ast.parse(code)
    except SyntaxError as error:
        return dict(verdict="Request changes",findings=[f"Line {error.lineno}: {error.msg}."],
                    summary="Python cannot parse this snippet.")
    issues=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.BoolOp) and isinstance(node.op,ast.Or) and len(node.values)==2:
            read,fallback=node.values
            if (isinstance(read,ast.Call) and isinstance(read.func,ast.Attribute)
                    and read.func.attr=='get' and len(read.args)==1 and not read.keywords
                    and isinstance(fallback,(ast.Constant,ast.UnaryOp))):
                issues.append(f"Line {node.lineno}: the fallback also replaces a stored 0, False or empty string. "
                              "If only missing keys should use the fallback, use mapping.get(key, fallback).")
        if isinstance(node,ast.Dict):
            seen={}
            for key in node.keys:
                if not isinstance(key,ast.Constant):
                    continue
                if key.value in seen:
                    issues.append(f"Line {key.lineno}: duplicate key {key.value!r} overwrites the value from line {seen[key.value]}.")
                seen[key.value]=key.lineno
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            defaults=node.args.defaults+node.args.kw_defaults
            for d in defaults:
                if isinstance(d,(ast.List,ast.Set,ast.Dict)):
                    issues.append(f"Line {d.lineno}: {node.name} shares a mutable default across calls. Use None and initialize it inside.")
        if isinstance(node,ast.Compare):
            for left,op,right in zip([node.left]+node.comparators,node.ops,node.comparators):
                if (isinstance(op,(ast.Is,ast.IsNot)) and any(isinstance(x,ast.Constant) and
                        type(x.value) in (str,int,float,bytes) for x in (left,right))):
                    issues.append(f"Line {node.lineno}: use value equality for this literal instead of object identity.")
    return dict(verdict="Request changes" if issues else "Comment",findings=issues,
                summary="Checked dictionary keys and fallbacks, mutable defaults and literal identity comparisons.")
