# `Gzip`, `Zlib`, `Deflate`

These make bytes smaller and bring them back. All three do the same and only wrap it differently. Take `Gzip` unless you have to
read or write a format that says otherwise.

```gdscript title=pack_a_text/pack_a_text.spite entry
uses console = Console()
uses gzip = Gzip()

func PackAText() {
    var text = "la la la la la la la la la la la la la la la la la la"
    var bytes: Buffer = text
    var packed = gzip.compress(bytes)
    var opened = gzip.decompress(packed)
    crash opened.class == Buffer
    var is_smaller = packed.filled_bytes < bytes.filled_bytes
    var is_same = opened == bytes
    console.print("smaller", is_smaller, "same", is_same)
}
```
```output
smaller true same true
```

| Write | You get |
|---|---|
| `gzip.compress(bytes)` | the packed bytes. Something short or random may get a little longer |
| `gzip.decompress(packed)` | the bytes from before, or `null` if this isn't gzip, is cut off, was damaged or opens into more than 1 GiB |

`Zlib` and `Deflate` have the same two.

| Class | You find it in | Notices damage |
|---|---|---|
| `Gzip` | `.gz` files, web servers | yes |
| `Zlib` | PNG pictures, git | yes |
| `Deflate` | the inside of ZIP files | only if the result makes no sense |

**A small gzip can open into something huge.** 48 KB can hold 50 MB of zeros, and all of it goes into memory. Refuse large packed bytes
from strangers before you open them: each byte can become about a thousand. The room grows with what is really unpacked, never by a size the bytes claim.

```gdscript title=three_wrappings/three_wrappings.spite entry
uses console = Console()
uses gzip = Gzip()
uses zlib = Zlib()

var deflate = Deflate()

func ThreeWrappings() {
    var bytes: Buffer = "la la la la la la la la la la la la"
    var wrapped = zlib.compress(bytes)
    var bare = deflate.compress(bytes)
    var from_zlib = zlib.decompress(wrapped)
    var from_deflate = deflate.decompress(bare)
    console.print(from_zlib == bytes, from_deflate == bytes)
    var packed = gzip.compress(bytes)
    packed.truncate(10)
    var cut_off = gzip.decompress(packed)
    console.print("cut off:", cut_off.class == Buffer)
}
```
```output
true true
cut off: false
```
