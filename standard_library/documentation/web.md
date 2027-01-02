# `Http.Client`

Asks web servers. It speaks plain HTTP, without encryption: it can't open an `https://` address, and everybody in between can read
what is sent. It is good for servers on your own computer or in your own network.

```gdscript title=weather/weather.spite entry
uses console = Console()
var http = Http.Client()

var _port = 80
var _all_went_well = 200

func Weather() {
    var address: IpAddress? = "weather.local"
    crash address
    var request = Http.Request()
    request.path = "/today?city=porto"
    var response = http.send(address, _port, request)
    if response and response.status == _all_went_well {
        var text = response.read_body_as_string()
        console.print(text)
    }
}
```

| Write | It does |
|---|---|
| `http.send(address, 80, request)` | sends an `Http.Request` and waits for the `Http.Response`. `null` if nobody answers or the answer isn't HTTP. An answer such as 404 is a response like any other |
| `http.close()` | ends the connections it kept |

The client keeps connections open and uses them again. It writes the headers `host` and `content-length` itself, and `host` holds the port unless that is 80. A `host` you set
yourself stays as it is. It doesn't follow redirects, doesn't keep cookies and doesn't unpack gzip. A first line over 8 KiB, over 32 KiB of headers
or more than 200 of them make the answer `null`.

If a kept connection turns out to be dead, the request is sent again on a new one. A `POST` or a `PATCH` is only sent again if the connection was dead before it was sent, because
a server may already have done what it asks: an order is never placed twice. Without an answer they are `null`. No request is sent again once its time has run out.

| Write | It does |
|---|---|
| `http.largest_body = 1000000` | the largest answer it takes, in bytes. A larger one is `null`, and so is a `content-length` or chunk size that isn't plain digits or that no number holds. It starts at 16 MB |
| `http.largest_idle = 2` | how many connections it keeps. It starts at 8 |
| `http.idle_limit = Duration(5, 'seconds')` | how long the server may be silent. A whole answer may take that long and one millisecond for each byte that came. After that the answer is `null`. It starts at `null`, which waits for ever, so set it for every server that isn't yours |

```gdscript title=asked_twice/answering.spite
func answer_two(port: Integer) {
    var server = Http.Server()
    crash server.listen_locally(port)
    var answered = 0
    while answered < 2 {
        var request = server.next_request()
        crash request
        var response = Http.Response()
        response.write_body_string("you asked for {request.path}")
        crash server.respond(request, response)
        answered = answered + 1
    }
    server.close()
}
```
```gdscript title=asked_twice/asked_twice.spite entry
uses console = Console()
uses program = Program()

var http = Http.Client()

var _port = 47447

func AskedTwice() {
    if program.environment("ANSWERS") != null {
        var answering = Answering()
        answering.answer_two(_port)
        return
    }
    start_the_server()
    http.idle_limit = Duration(5, 'seconds')
    http.largest_idle = 2
    show("/first")
    http.largest_body = 4
    show("/second")
    http.close()
}

func start_the_server() {
    var path = program.executable_path()
    crash path
    var other = Process(path, [])
    other.environment_variables["ANSWERS"] = "true"
    crash other.start()
    var a_moment = Duration(20, 'milliseconds')
    var knocking = Tcp.Client()
    while not knocking.connect_locally(_port) {
        program.sleep(a_moment)
    }
    knocking.close()
}

func show(path: String) {
    var here: IpAddress = "127.0.0.1"
    var request = Http.Request()
    request.path = path
    var response = http.send(here, _port, request)
    if response {
        var text = response.read_body_as_string()
        console.print(response.status, text)
    } else {
        console.print("no answer that is small enough")
    }
}
```
```output
200 you asked for /first
no answer that is small enough
```

# `Http.Server`

Answers browsers and other programs. It takes one request after the other, in a loop you write.

```gdscript title=small_server/small_server.spite entry
uses console = Console()

var _port = 47433

func SmallServer() {
    var server = Http.Server()
    crash server.listen_locally(_port)
    var visitor = Tcp.Client()
    crash visitor.connect_locally(_port)
    crash visitor.write_string("GET /hello HTTP/1.1\r\nhost: localhost\r\n\r\n")
    var request = server.next_request()
    crash request
    var response = Http.Response()
    if request.path == "/hello" {
        response.write_body_string("hello yourself")
    } else {
        response.status = 404
    }
    crash server.respond(request, response)
    var first_line = visitor.read_line()
    console.print(request.method, request.path, "->", first_line)
}
```
```output
GET /hello -> HTTP/1.1 200 OK
```

The visitor in this example is only there so that it runs by itself. Yours are browsers.

| Write | It does |
|---|---|
| `server.listen_locally(8080)` | answers programs on this computer. `false` if it can't, usually because another program has the port |
| `server.listen_at_any_free_port()` | the same, at a port that the system chooses. `server.port` says which, and is 0 while nothing listens |
| `server.listen_everywhere(8080)` | answers everybody who can reach this computer |
| `server.next_request()` | waits for the next `Http.Request`. `null` if the server doesn't listen any more |
| `server.respond(request, response)` | sends your answer. `false` if the visitor is gone |
| `server.close()` | stops, and ends all connections |

Answer each request once, also when something went wrong: otherwise the visitor waits. A request that isn't proper HTTP is answered with
400 for you, and you never see it.

| Write | It does |
|---|---|
| `server.largest_body = 100000` | the largest body it takes, in bytes. More is answered with 400. It starts at 1 MB |
| `server.idle_limit = Duration(20, 'seconds')` | how long a visitor may send nothing, or take nothing of your answer. It starts at 5 seconds |
| `server.largest_waiting = 200` | how many such connections it keeps. It starts at 64 |

```gdscript title=strict_server/strict_server.spite entry network
uses console = Console()

var _port = 47448

func StrictServer() {
    var server = Http.Server()
    server.largest_body = 100000
    server.idle_limit = Duration(20, 'seconds')
    server.largest_waiting = 200
    var is_open = server.listen_everywhere(_port)
    console.print(is_open)
    server.close()
    var request = server.next_request()
    if not request {
        console.print("nobody can ask any more")
    }
}
```
```output
true
nobody can ask any more
```

### HTTP limits

**One visitor can't hold up the others.** `next_request` reads from every connection as its bytes arrive and answers the first request that is whole, so a visitor who
stops in the middle of one delays nobody. A server only reads while your program waits in `next_request`, and only that time counts:

| A visitor who | The server |
|---|---|
| takes nothing of the answer for `idle_limit` | closes the connection, and `respond` answers `false` |
| sends nothing for `idle_limit`, between two requests or in the middle of one | closes the connection |
| takes longer over a request than `idle_limit` and one millisecond for each byte that has arrived | closes the connection |
| sends a first line over 8 KiB | answers `414 URI Too Long` and closes |
| sends over 32 KiB of headers, or over 200 of them | answers `431 Request Header Fields Too Large` and closes |
| says that the body is larger than `largest_body` | answers `400 Bad Request` and closes |
| gives `content-length` or `host` twice, a length that isn't plain digits, a `transfer-encoding`, or a character that HTTP doesn't allow | answers `400 Bad Request` and closes |

When more than `largest_waiting` + 192 connections are open, the one that has been silent for longest makes room for a new one. Bodies still arriving hold at most 32
times `largest_body` together, and a length that a visitor only claims reserves nothing.

For HTTPS, put a well known web server in front and use `listen_locally`.

# `Http.Request`

What a visitor asks. You read the ones from a server and fill in your own for a client.

| Write | You get |
|---|---|
| `request.method` | `GET`, `POST` and so on. `GET` in a new one |
| `request.path` | what is asked for, with everything after the `?`. `/` in a new one. It is as it was sent: `%20` is still `%20` |
| `request.version` | `HTTP/1.1` or `HTTP/1.0` |
| `request.header("Accept")` | what this header says, or `null`. Big and small letters don't matter |
| `request.read_body_as_string()` | the body as a text, or `null` if it isn't valid UTF-8 text. Empty if there is none |
| `request.read_body_as_buffer()` | the body as a [`Buffer`](bytes.md) |

| Write | It does |
|---|---|
| `request.set_header("Accept", "text/plain")` | sets a header |
| `request.write_body_string("hello")`, `request.write_body_buffer(bytes)` | sets the body |

`request.headers` holds all headers, with names in small letters. If one was sent twice, you get the last.

Everything in a request comes from a stranger: the path, the headers and the body. Never use `path` as the name of a file without the check
in [files.md](files.md#file-names-from-other-people).

```gdscript title=filled_request/filled_request.spite entry
uses console = Console()

func FilledRequest() {
    var request = Http.Request()
    console.print(request.method, request.path, request.version)
    request.method = "POST"
    request.path = "/scores"
    request.set_header("Accept", "text/plain")
    request.write_body_string("Ada 12")
    var accepted = request.header("ACCEPT")
    var missing = request.header("cookie")
    var body = request.read_body_as_string()
    var bytes = request.read_body_as_buffer()
    console.print(accepted, missing, body, bytes.filled_bytes)
    var names = request.headers.keys()
    console.print(names)
}
```
```output
GET / HTTP/1.1
text/plain null Ada 12 6
[accept]
```

# `Http.Response`

What comes back.

| Write | You get |
|---|---|
| `response.status` | 200 if all went well, as in a new one. 404 if there is no such thing, and so on |
| `response.reason` | the words for it: `OK`, `Not Found` |
| `response.header("Content-Type")` | what this header says, or `null` |
| `response.read_body_as_string()`, `response.read_body_as_buffer()` | the body, as in a request |

| Write | It does |
|---|---|
| `response.status = 404` | sets the number |
| `response.set_header("Content-Type", "text/html; charset=utf-8")` | sets a header. Set this one for everything a browser shows |
| `response.write_body_string("hello")`, `response.write_body_buffer(bytes)` | sets the body |

`response.headers` holds all headers, with names in small letters. You don't set `content-length` or `connection`: the server does.

**A text from a stranger can't add headers of its own.** With a line end in a header, a method or a path it could, or even send a whole
second request. So a message with one is never sent: `send` answers `null`, `respond` answers `false` and ends the connection, and
`connect` of a WebSocket answers `false`. The same happens for a path that is empty or has a space in it, and for a header's name with
anything but letters, digits and a few signs such as `-`. The headers that say where a message ends, `content-length` and
`transfer-encoding`, are always the library's own.

```gdscript title=filled_response/filled_response.spite entry
uses console = Console()

func FilledResponse() {
    var response = Http.Response()
    console.print(response.status, response.reason)
    response.status = 404
    response.set_header("Content-Type", "text/plain")
    var page: Buffer = "no such page"
    response.write_body_buffer(page)
    var kind = response.header("content-type")
    var body = response.read_body_as_string()
    console.print(response.reason, kind, body)
}
```
```output
200 OK
Not Found text/plain no such page
```

# `WebSocket.Client`, `WebSocket.Connection`

A connection that stays open, where both sides send messages whenever they like: for chats, for games in a browser. A message
arrives whole or not at all. A `WebSocket.Client` calls, a [`WebSocket.Server`](#websocketserver) gets a `WebSocket.Connection`.

```gdscript title=chat/chat.spite entry
uses console = Console()
var chat = WebSocket.Client()

var _port = 8080

func Chat() {
    var address: IpAddress = "127.0.0.1"
    var request = Http.Request()
    request.path = "/chat"
    crash chat.connect(address, _port, request)
    crash chat.send_string("hello")
    var message = chat.receive()
    while message {
        var text = message.read_as_string()
        console.print(text)
        message = chat.receive()
    }
    console.print("ended with", chat.close_code)
}
```

| Write | It does |
|---|---|
| `chat.connect(address, 8080, request)` | connects. `path` and headers come from the [`Http.Request`](#httprequest). `false` if nobody answers or it isn't a WebSocket server. **Stops the program** if you call it a second time after it worked, for a request that isn't a `GET` without a body, or for headers it sets itself, such as `upgrade` |

Only the client has that one. Like `Http.Client` it can't do encrypted addresses, `wss://`. Both sides have these:

| Write | It does |
|---|---|
| `chat.send_string("hello")` | sends a text. `false` if the connection has ended |
| `chat.send_buffer(bytes)` | sends bytes |
| `chat.receive()` | waits for the next `WebSocket.Message`. `null` when the connection has ended |
| `chat.close()` | says goodbye. Go on with `receive()` until it answers `null`: then you have what was on its way, and the other side surely got the goodbye |
| `chat.send_ping(bytes)` | asks the other side for a sign of life. **Stops the program** for more than 125 bytes |

| Write | You get |
|---|---|
| `chat.closed` | whether it has ended |
| `chat.close_code` | why, or `null` as long as it is open. 1000 is a normal end, 1001 means the other side left, 1006 that the connection broke |
| `chat.close_reason` | a text the other side gave with it, often empty |
| `chat.last_pong` | the bytes of the last answer to a ping, or `null` |

A connection that you let go without `close()` is cut, and the other side sees 1006.

On a client that never connected, sending, `close()` and `close_reason` **stop the program**. Pings from the other side are answered for
you while you wait in `receive()`.

A `WebSocket.Connection` also has `largest_message`, the longest message it takes. It starts at 16 MB. A longer one ends the
connection with 1009. A message that breaks the rules ends it with 1002, a text that isn't UTF-8 with 1007.

# `WebSocket.Server`

Sits on top of an [`Http.Server`](#httpserver), on the same port. `server.port` answers that port. You ask each request whether it wants a WebSocket.

```gdscript title=web_example_1/web_example_1.spite entry
var http = Http.Server()
var sockets = WebSocket.Server(http)

func serve() {
    var request = http.next_request()
    fallback request
    var is_ours = request.header("origin") == "https://chat.example.com"
    if not sockets.asks_to_upgrade(request) or not is_ours {
        var page = Http.Response()
        page.write_body_string("a page")
        fallback http.respond(request, page)
        return
    }
    var visitor = sockets.accept(request)
    fallback visitor
    fallback visitor.send_string("welcome")
}
```

| Write | You get |
|---|---|
| `sockets.asks_to_upgrade(request)` | whether it wants a WebSocket |
| `sockets.accept(request)` | the `WebSocket.Connection`, or `null` if the request was wrong. It has been answered then. **Stops the program** if the request doesn't ask for a WebSocket |

**Look at `origin` first**, as in the example. Any page on the web can open a WebSocket to your server from the browser of somebody who is
logged in there, and the browser sends their cookies along. `origin` tells you which page it was. The server doesn't check it for you.

# `WebSocket.Message`

| Write | You get |
|---|---|
| `message.is_text` | whether it was sent as a text |
| `message.read_as_string()` | the text, or `null` if it was sent as bytes |
| `message.read_as_buffer()` | the bytes, for both kinds |

```gdscript title=short_chat/answering.spite
var http = Http.Server()
var sockets = WebSocket.Server(http)

func answer_one(port: Integer) {
    crash http.listen_locally(port)
    var request = http.next_request()
    crash request
    crash sockets.asks_to_upgrade(request)
    var visitor = sockets.accept(request)
    crash visitor
    var message = visitor.receive()
    crash message
    var text = message.read_as_string()
    crash visitor.send_string("you said {text}")
    var bytes = message.read_as_buffer()
    crash visitor.send_buffer(bytes)
    var nothing = visitor.receive()
    crash nothing == null
    http.close()
}
```
```gdscript title=short_chat/short_chat.spite entry
uses console = Console()
uses program = Program()

var chat = WebSocket.Client()

var _port = 47449

func ShortChat() {
    if program.environment("ANSWERS") != null {
        var answering = Answering()
        answering.answer_one(_port)
        return
    }
    start_the_server()
    var sign: Buffer = "still there?"
    crash chat.send_ping(sign)
    crash chat.send_string("hello")
    hear()
    hear()
    console.print("the ping came back:", chat.last_pong == sign)
    chat.close()
    hear()
    console.print("closed", chat.closed, "with", chat.close_code, chat.close_reason.is_empty)
}

func start_the_server() {
    var path = program.executable_path()
    crash path
    var other = Process(path, [])
    other.environment_variables["ANSWERS"] = "true"
    crash other.start()
    var here: IpAddress = "127.0.0.1"
    var request = Http.Request()
    request.path = "/chat"
    var a_moment = Duration(20, 'milliseconds')
    while not chat.connect(here, _port, request) {
        program.sleep(a_moment)
    }
}

func hear() {
    var message = chat.receive()
    if message {
        var text = message.read_as_string()
        var bytes = message.read_as_buffer()
        console.print("a text", message.is_text, text, bytes.filled_bytes)
    } else {
        console.print("nothing more")
    }
}
```
```output
a text true you said hello 14
a text false null 5
the ping came back: true
nothing more
closed true with 1000 true
```
