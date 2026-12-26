# `Cryptography.Argon2`

Keeps passwords. You never store a password itself: you store what `hash` makes of it. Nobody can turn that back into the password,
and trying out many is slow on purpose.

```gdscript title=keep_a_password/keep_a_password.spite entry
uses console = Console()
uses argon = Cryptography.Argon2()

func KeepAPassword() {
    var stored = argon.hash("correct horse")
    crash stored.class == String
    var right = argon.verify("correct horse", stored)
    var wrong = argon.verify("wrong horse", stored)
    var damaged = argon.verify("correct horse", "nonsense")
    console.print("right", right, "wrong", wrong, "damaged", damaged)
}
```
```output
right true wrong false damaged null
```

| Write | You get |
|---|---|
| `argon.hash(password)` | a text to store. It is different every time, also for the same password. `null` if the system gave no random bytes |
| `argon.verify(password, stored)` | whether this is the password. `null` if `stored` isn't such a text, so a damaged file doesn't look like a wrong password |
| `argon.derive(password, salt, 3, 65536, 1, 32)` | bytes made from a password, to use as a key. **Stops the program** for numbers that make no sense |

`verify` is a `Boolean?`. Only let somebody in when it is `true`.

Each `hash` or `verify` takes part of a second and 64 MB of memory. If anybody can ask your server to log in, limit how many of
these run at once.

`derive` takes `password` and `salt` as a [`Buffer`](bytes.md). The numbers are how often it goes over the memory, how much memory in KB (at
least 8 for each lane, at most 2,000,000), how many lanes, and how many bytes you want, at least 4. Make the salt with
`SecureRandom`, 16 bytes, and store it next to the result. The same input always gives the same bytes.

```gdscript title=key_from_a_password/key_from_a_password.spite entry
uses console = Console()
uses argon = Cryptography.Argon2()

func KeyFromAPassword() {
    var password: Buffer = "correct horse"
    var salt: Buffer = "sixteen letters!"
    var key = argon.derive(password, salt, 1, 8, 1, 32)
    var again = argon.derive(password, salt, 1, 8, 1, 32)
    var other_salt: Buffer = "letters sixteen!"
    var other = argon.derive(password, other_salt, 1, 8, 1, 32)
    console.print(key.filled_bytes, key == again, key == other)
}
```
```output
32 true false
```

# `Cryptography.SecureRandom`

Random bytes nobody can guess, from the system: for keys, salts, or the text in a password reset link.

```gdscript title=reset_link/reset_link.spite entry
uses console = Console()
uses random = Cryptography.SecureRandom()
uses base64 = Base64()

func ResetLink() {
    var bytes = random.random_buffer(16)
    crash bytes.class == Buffer
    var token = base64.encode_url(bytes)
    console.print("a token of", token.length, "letters")
}
```
```output
a token of 22 letters
```

| Write | You get |
|---|---|
| `random.random_buffer(16)` | that many bytes, or `null` if the system gave none, and for a number below 0 |

Take 16 bytes or more for anything that has to stay secret. For dice and cards, [`Random`](random.md) is quicker and can repeat a game.
Never use that one for secrets.

# `Cryptography.Sha256`

Makes 32 bytes out of any number of bytes. The same bytes always give the same result, and any change gives another.

```gdscript title=signed_message/signed_message.spite entry
uses console = Console()
uses sha256 = Cryptography.Sha256()
uses random = Cryptography.SecureRandom()

var _key: Buffer = "a secret both sides know"

func SignedMessage() {
    var message: Buffer = "pay Ada 10"
    var changed: Buffer = "pay Ada 1000"
    var signature = sha256.hmac(_key, message)
    var as_sent = is_signed(message, signature)
    var after_a_change = is_signed(changed, signature)
    console.print("as sent", as_sent, "changed", after_a_change)
}

func is_signed(message: Buffer, signature: Buffer): Boolean {
    var once = random.random_buffer(32)
    fallback once.class == Buffer
    var expected = sha256.hmac(_key, message)
    var mine = sha256.hmac(once, expected)
    var theirs = sha256.hmac(once, signature)
    return mine == theirs
}
```
```output
as sent true changed false
```

| Write | You get |
|---|---|
| `sha256.hash(bytes)` | 32 bytes that stand for all of it, to see whether something changed |
| `sha256.hmac(key, message)` | 32 bytes that only somebody with the key can make, to see who sent it |

A bare `hash` doesn't tell you who made it: whoever changes the bytes can also make the new hash. Use `hmac` with a secret key for that.

**Don't compare a signature with `==` alone.** `==` stops at the first byte that differs, so the time it takes tells a stranger how
much was right. `is_signed` above guards against that: it mixes both sides with a key made for this one question, and then the time tells nothing.

**Never use `Sha256` for passwords.** It is fast, and so is guessing. That is what `Argon2` is for.

```gdscript title=changed_file/changed_file.spite entry
uses console = Console()
uses sha256 = Cryptography.Sha256()

func ChangedFile() {
    var before: Buffer = "three goblins"
    var after: Buffer = "four goblins"
    var first = sha256.hash(before)
    var second = sha256.hash(after)
    console.print(first.filled_bytes, first == second)
}
```
```output
32 false
```
