# joloz examples

Worked examples for joloz: each one shows a small input with a type diff problem and the exact report it produces.

## Example 1

```
$ joloz sample1.txt
joloz: row 1: fix (type diff)
```

Exit status: 1.

## Example 2

```
$ joloz sample2.txt
joloz: row 2: warn (type diff)
```

Exit status: 1.

## Example 3

```
$ joloz sample3.txt
joloz: row 3: ok (type diff)
```

Exit status: 0.

