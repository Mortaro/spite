# `IpAddress`

The address of a computer, such as `192.168.1.20` or `2001:db8::7`. Everything that connects somewhere takes one, with the port as a
number beside it.

```gdscript title=read_an_address/read_an_address.spite entry
uses console = Console()

func ReadAnAddress() {
    var printer: IpAddress = "192.168.1.20"
    console.print(printer, "is IPv4:", printer.is_ipv4)
    var typed = "192.168.1.300"
    var address: IpAddress? = typed
    if address == null {
        console.print("that isn't an address")
    }
}
```
```output
192.168.1.20 is IPv4: true
that isn't an address
```

| Write | You get |
|---|---|
| `var address: IpAddress? = text` | the address in a text, or the first one of a name such as `"example.com"`. `null` if it is neither, or nobody has that name |
| `address.is_ipv4`, `address.is_ipv6` | which kind it is |
| `address == other` | whether both are the same address |
| `"{address}"` | its text |
| `IpAddress()` | `0.0.0.0` |

A name can have several addresses. `"example.com".resolve_ip_addresses()` answers a list of all, IPv4 first, and an empty one if there
are none.

Asking for a name asks the network, and your thread stands still until the answer comes. An address remembers the name it came from:
[`Http.Client`](web.md) and `Tls.Client` need it.

If the name or address comes from a stranger, look at the address and not at the text before you connect. Any name can lead to your
own computer or to one in your own network.

```gdscript title=two_kinds/two_kinds.spite entry
uses console = Console()

func TwoKinds() {
    var old: IpAddress = "127.0.0.1"
    var new: IpAddress = "2001:db8::7"
    console.print(new, old.is_ipv4, new.is_ipv4, new.is_ipv6)
    var nowhere = IpAddress()
    console.print(nowhere, old == nowhere)
    var addresses = "127.0.0.1".resolve_ip_addresses()
    console.print(addresses.count, addresses.first == old)
}
```
```output
2001:db8::7 true false true
0.0.0.0 false
1 true
```

# `Tcp.Client`, `Tcp.Connection`

A connection to another program, on this computer or far away. Both ends can write and read, and everything arrives once and in
order. A `Tcp.Client` is the end that calls. A `Tcp.Connection` is what the [server](#tcpserver) gets for each caller.

```gdscript title=ask_and_answer/ask_and_answer.spite entry
uses console = Console()

var _port = 47431

func AskAndAnswer() {
    var server = Tcp.Server()
    crash server.listen_locally(_port)
    var client = Tcp.Client()
    crash client.connect_locally(_port)
    var caller = server.accept()
    crash caller
    crash client.write_line("how are you?")
    var question = caller.read_line()
    console.print("asked:", question)
    crash caller.write_line("fine")
    var answer = client.read_line()
    console.print("answered:", answer)
    client.close()
    var more = caller.read_line()
    console.print("after that:", more, caller.closed)
}
```
```output
asked: how are you?
answered: fine
after that: null true
```

## Connect

Only a `Tcp.Client` has these.

| Write | It does |
|---|---|
| `client.connect(address, 8080)` | connects. `false` if nobody answers there. It ends the connection the client had before |
| `client.connect_locally(8080)` | the same with this computer, `127.0.0.1` |

A port is a number from 0 to 65535. For any other, connecting, listening, opening and sending answer `false`. On Linux only
an administrator may listen on a port below 1024, unless the system is set up otherwise. For anybody else that is `false` too.

## Read and write

| Write | You get |
|---|---|
| `client.read_line()` | the next line, without its end. `null` if the other side ended before a whole line came, or if it isn't valid UTF-8 text |
| `client.read_as_string()` | what has arrived, at least one letter. `null` once the connection has ended, or if it isn't valid UTF-8 text |
| `client.read_as_buffer()` | what has arrived as a [`Buffer`](bytes.md), at least one byte. `null` once the connection has ended |

| Write | It does |
|---|---|
| `client.write_line("hello")` | sends the text and a line end. `false` if the connection has ended |
| `client.write_string("hello")` | sends the text as it is |
| `client.write_buffer(bytes)` | sends the bytes |
| `client.close()` | ends the connection |

TCP knows no messages: what the other side wrote in one go may arrive in pieces, and two texts may arrive as one. End each message
with a line end and use `read_line`, or send how long it is first.

**Every read waits** until something comes or the other side ends, for ever if you set no [`idle_limit`](#a-silent-client). Where the compiler can let other work go on
meanwhile, it does ([concurrency.md](../../documentation/concurrency.md#what-the-compiler-does-at-a-wait)).

### A line has an end

A line ends at 64 MiB, on a `Tls` connection too. If more comes without a line end, `read_line` ends the connection and answers `null`. Many strangers at once can
still fill your memory with that. If you expect short lines from strangers, use `read_as_buffer` and stop when you have more than you expect.

### A silent client

Anybody can connect and then say nothing. `client.idle_limit = Duration(5, 'seconds')` ends that wait: the read answers `null`, the write `false`, and the connection
is `closed`, as if the other side had left. It starts at `null`, which waits for ever.
A `Tls.Connection` has it too, and one set on a `Tcp.Client` holds for each `connect`.

A read ends when nothing has come for that long. A line that comes a letter at a time ends too: after its first bytes it has `idle_limit` and one millisecond for each
byte. A write ends when the other side has taken nothing for that long. Set it on every connection a stranger can open, and leave it `null` for one that may rightly
be silent for minutes, like a chat. An `Http.Server` sets its own.

`null` can mean "ended" or "not a text": `closed` tells you which.

## Who is it

| Write | You get |
|---|---|
| `client.closed` | whether the connection has ended. You notice it when you read or write |
| `client.remote_address`, `client.remote_port` | who is at the other end. **Stops the program** on a client that never connected |

Both stay after the connection ended.

```gdscript title=who_calls/who_calls.spite entry
uses console = Console()

var _port = 47442

func WhoCalls() {
    var server = Tcp.Server()
    crash server.listen_locally(_port)
    var here: IpAddress = "127.0.0.1"
    var client = Tcp.Client()
    crash client.connect(here, _port)
    var caller = server.accept()
    crash caller
    console.print(caller.remote_address, client.remote_port == _port)
    var bytes: Buffer = "one "
    crash client.write_buffer(bytes)
    crash client.write_string("two\n")
    var line = caller.read_line()
    console.print(line)
    client.close()
    caller.close()
    server.close()
}
```
```output
127.0.0.1 true
one two
```

# `Tcp.Server`

Waits for others to connect. The example is [above](#tcpclient-tcpconnection).

| Write | It does |
|---|---|
| `server.listen_locally(8080)` | lets programs on this computer connect. `false` if it can't, usually because another program has the port |
| `server.listen_at_any_free_port()` | lets programs on this computer connect, at a port that the system chooses. `server.port` says which one: 0 while nothing listens |
| `server.listen_everywhere(8080)` | lets everybody connect who can reach this computer. Windows may ask whether you allow that |
| `server.listen_at(address, 8080)` | only on the one network that has this address |
| `server.accept()` | waits for the next one and answers a `Tcp.Connection`. `null` if the server doesn't listen |
| `server.close()` | stops listening. Connections you already have go on |
| `server.closed` | answers whether it doesn't listen |

Two programs can't listen at one port, so a program that only talks to itself, such as a test, lets the system choose. `Http.Server`,
`Tls.Server` and `Udp.Server` have the same `listen_at_any_free_port()` and `port`, and a `WebSocket.Server` answers the port of its `Http.Server`.

```gdscript title=any_free_port/any_free_port.spite entry network
uses console = Console()

func AnyFreePort() {
    var server = Tcp.Server()
    console.print(server.port)
    crash server.listen_at_any_free_port()
    var here: IpAddress = "127.0.0.1"
    var client = Tcp.Client()
    crash client.connect(here, server.port)
    console.print(client.remote_port == server.port)
    client.close()
    server.close()
    console.print(server.port)
}
```
```output
0
true
0
```

Nothing on a plain TCP connection is secret, and nobody proves who they are. For that there is [TLS](#tlsclient-tlsconnection).

```gdscript title=open_doors/open_doors.spite entry network
uses console = Console()

var _port = 47443

func OpenDoors() {
    var here: IpAddress = "127.0.0.1"
    var server = Tcp.Server()
    var is_open = server.listen_at(here, _port)
    server.close()
    var is_open_again = server.listen_everywhere(_port)
    console.print(is_open, is_open_again)
    server.close()
}
```
```output
true true
```

# `Udp.Client`, `Udp.Server`

Sends single packets, called datagrams. They are quick, but one may get lost, come twice or come late, and nobody tells you. Games use
that for what is old in a moment anyway. A `Udp.Server` has a port that others know, a `Udp.Client` gets one from the system.

```gdscript title=send_a_packet/send_a_packet.spite entry
uses console = Console()

var _port = 47432

func SendAPacket() {
    var server = Udp.Server()
    crash server.open_locally(_port)
    var other = Udp.Server()
    crash other.open_locally(0)
    var here: IpAddress = "127.0.0.1"
    var position: Buffer = "x 12 y 7"
    crash other.send_to(here, _port, position)
    var datagram = server.receive()
    crash datagram
    var text = datagram.read_as_string()
    var is_known = datagram.sender_port == other.port
    console.print(text, "from", datagram.sender_address, is_known)
}
```
```output
x 12 y 7 from 127.0.0.1 true
```

Open it first. Only a `Udp.Server` has the first three, only a `Udp.Client` the last.

| Write | It does |
|---|---|
| `server.open_locally(8080)` | for this computer only. Port 0 lets the system choose |
| `server.listen_at_any_free_port()` | for this computer only, on a port that the system chooses. `server.port` says which |
| `server.open_everywhere(8080)` | for everybody who can reach this computer |
| `server.open_at(address, 8080)` | only on the network that has this address |
| `client.open()` | for everybody, on a port the system chooses |

Each answers `false` if it can't, usually because another program has the port. After that both have these:

| Write | It does |
|---|---|
| `client.send_to(address, 8080, bytes)` | sends one datagram. `true` means that it left, not that it arrived. `false` if it is too large, can't go there, or the socket isn't open |
| `client.receive()` | waits for the next one and answers a `Udp.Datagram`. `null` once it is closed |
| `client.port` | answers its port. **Stops the program** if it isn't open. A `Udp.Server` answers 0 then |
| `client.close()` | closes it |

Keep a datagram under about 1200 bytes. Larger ones get lost more often, and more than 65507 bytes can't be sent at all.

```gdscript title=any_port/any_port.spite entry network
uses console = Console()

var _port = 47444

func AnyPort() {
    var here: IpAddress = "127.0.0.1"
    var server = Udp.Server()
    crash server.open_at(here, _port)
    var client = Udp.Client()
    crash client.open()
    console.print(server.port, client.port > 0)
    var bytes: Buffer = "hello"
    crash client.send_to(here, _port, bytes)
    var datagram = server.receive()
    crash datagram
    var text = datagram.read_as_string()
    console.print(text)
    server.close()
    var is_open = server.open_everywhere(_port)
    console.print(is_open)
    server.close()
}
```
```output
47444 true
hello
true
```

# `Udp.Datagram`

One packet that came in.

| Write | You get |
|---|---|
| `datagram.read_as_buffer()` | its bytes. It may be empty |
| `datagram.read_as_string()` | its text, or `null` if it isn't valid UTF-8 text |
| `datagram.sender_address`, `datagram.sender_port` | who says that they sent it |

Anybody can write a false sender into a datagram. Never take it as proof of who somebody is, and don't send large answers to small
questions, or others will use you to flood somebody.

`Udp.Datagram(bytes, address, 8080)` makes one yourself, for example in a test.

```gdscript title=made_datagram/made_datagram.spite entry
uses console = Console()

var _port = 47441

func MadeDatagram() {
    var bytes: Buffer = "x 12"
    var sender: IpAddress = "192.168.1.20"
    var datagram = Udp.Datagram(bytes, sender, _port)
    var read = datagram.read_as_buffer()
    console.print(read.filled_bytes, datagram.sender_address, datagram.sender_port)
}
```
```output
4 192.168.1.20 47441
```

# `Tls.Client`, `Tls.Connection`

TCP that nobody in between can read or change, and where the client knows which server it talks to. A `Tls.Client` calls, and the
[`Tls.Server`](#tlsserver) gets a `Tls.Connection`.

```gdscript title=secret_greeting/secret_greeting.spite entry
uses console = Console()

var _port = 853

func SecretGreeting() {
    var client = Tls.Client()
    var address: IpAddress? = "example.com"
    crash address
    if client.connect(address, _port) {
        crash client.write_line("hello")
    } else {
        console.print(client.refusal)
    }
}
```

| Write | It does |
|---|---|
| `client.connect(address, 443)` | connects and checks the server's certificate. `false` if nobody answers or the certificate isn't right |
| `client.connect_locally(443)` | the same with this computer. The certificate has to be for `localhost` |
| `client.refusal` | answers in words why the last `connect` failed. Empty if it didn't |
| `client.trust(certificate)` | also accepts a server that shows exactly this certificate. For tests with one you made yourself. A server whose certificate was only signed by this one is still refused |

`connect` checks that somebody your system trusts signed the certificate, that it is for the name you asked for, and that it hasn't
run out. So make the address from the name, `"example.com"`, and not from numbers. It doesn't ask whether the certificate was called
back early.

Once connected, both have what a [`Tcp.Connection`](#read-and-write) has, and it works the same way:

| Write | You get |
|---|---|
| `client.read_line()`, `client.read_as_string()`, `client.read_as_buffer()` | what the other side sent, or `null` |
| `client.write_line("hello")`, `client.write_string("hello")`, `client.write_buffer(bytes)` | whether it could be sent. An empty text sends nothing and is `true` |
| `client.closed`, `client.remote_address`, `client.remote_port` | whether it ended, and who is at the other end |
| `client.close()` | nothing. It says goodbye and ends the connection |
| `client.idle_limit = Duration(5, 'seconds')` | nothing. It sets how long [the other side may be silent](#a-silent-client) |

A connection that you let go without `close()` is cut, with no goodbye.

An end that somebody in between forced looks like any other end. So let the other side say when it is done, in a last line for
example, if a cut-off answer would be bad.

On Linux this needs OpenSSL 3 (`libssl.so.3`), which nearly every system has. Without it `connect` answers `false` and `refusal` says so, and there is no
[certificate](#tlscertificate) either: reading one with a private key answers `null` and `make_self_signed` answers `false`.

```gdscript title=trusted_friend/host.spite
var server = Tls.Server()

func answer_one() {
    var visitor = server.accept()
    crash visitor
    visitor.idle_limit = Duration(5, 'seconds')
    var question = visitor.read_line()
    crash visitor.write_line("you asked: {question}")
    visitor.close()
}
```
```gdscript title=trusted_friend/visitor.spite
var heard = List<String>()
var is_done = false

func ask(certificate: Tls.Certificate, port: Integer) {
    var client = Tls.Client()
    client.trust(certificate)
    crash client.connect_locally(port)
    var bytes: Buffer = "how are "
    crash client.write_buffer(bytes)
    crash client.write_string("you?\n")
    var answer = client.read_line()
    heard.append("{answer}")
    heard.append("{client.remote_address} {client.refusal.is_empty}")
    client.close()
    is_done = true
}
```
```gdscript title=trusted_friend/trusted_friend.spite entry
uses console = Console()
uses program = Program()

var _port = 47445

func TrustedFriend() {
    var certificate = Tls.Certificate()
    crash certificate.make_self_signed("localhost")
    var host = Host()
    host.server.certificate = certificate
    crash host.server.listen_locally(_port)
    var visitor = Visitor()
    var a_moment = Duration(1, 'milliseconds')
    var has_started = false
    while not visitor.is_done {
        if not has_started {
            has_started = true
            host.answer_one()
            visitor.ask(certificate, _port)
        }
        program.sleep(a_moment)
    }
    visitor.heard.each(show)
    host.server.close()
}

func show(line: String) {
    console.print(line)
}
```
```output
you asked: how are you?
127.0.0.1 true
```

# `Tls.Server`

Give it a certificate, and it works like a [`Tcp.Server`](#tcpserver).

| Write | It does |
|---|---|
| `server.certificate = certificate` | what it shows to those who connect, with the private key. Set it first |
| `server.listen_locally(8443)`, `server.listen_everywhere(8443)`, `server.listen_at(address, 8443)` | starts listening. `false` if it can't, or if there is no certificate with a private key |
| `server.listen_at_any_free_port()` | the same on this computer only, at a port that the system chooses. `server.port` says which, and is 0 while nothing listens |
| `server.accept()` | waits for the next one and answers a `Tls.Connection`, or `null` if the server doesn't listen |
| `server.close()` | stops listening |

The server doesn't know who the client is. Let people log in if that matters.

```gdscript title=no_certificate/no_certificate.spite entry network
uses console = Console()

var _port = 47446

func NoCertificate() {
    var server = Tls.Server()
    var without = server.listen_locally(_port)
    var certificate = Tls.Certificate()
    crash certificate.make_self_signed("localhost")
    server.certificate = certificate
    var here: IpAddress = "127.0.0.1"
    var with_one = server.listen_at(here, _port)
    server.close()
    var everywhere = server.listen_everywhere(_port)
    console.print(without, with_one, everywhere)
    server.close()
}
```
```output
false true true
```

# `Tls.Certificate`

What a server shows to prove who it is.

```gdscript title=own_certificate/own_certificate.spite entry
uses console = Console()

func OwnCertificate() {
    var certificate = Tls.Certificate()
    crash certificate.make_self_signed("localhost")
    var text: String = certificate
    var opening = text.starts_with("-----BEGIN CERTIFICATE-----")
    var has_the_key = text.contains("PRIVATE KEY")
    console.print("a certificate:", opening, "with the key:", has_the_key)
}
```
```output
a certificate: true with the key: false
```

| Write | You get |
|---|---|
| `var certificate: Tls.Certificate? = text` | the one in a PEM text, as Let's Encrypt gives you: the certificates first, its own and then those that signed it, and then the private key. A server sends all of them. `null` if there is none or something is wrong with it |
| `"{certificate}"` | the certificate as PEM text, never the private key. You can give it to anybody |
| `Tls.Certificate()` | an empty one |

| Write | It does |
|---|---|
| `certificate.make_self_signed("localhost")` | makes a new key and a certificate for that name, good for a year. Only for tests: nobody trusts it unless you tell them to with `trust`. `false` if the system can't |

The private key must be in a block called `PRIVATE KEY`. One called `RSA PRIVATE KEY` or `EC PRIVATE KEY` isn't read.

On Windows the key is kept in the key store of the user the program runs as. That store refuses it while nobody is signed in, such as in a program started over ssh or as a
service. Then it goes into the store of the computer, where only that user and the computer's administrators can read it. It can't be exported from either. The key leaves the
store when the certificate is let go of. If a program is ended before that, the next certificate the same user makes removes the key it left.
