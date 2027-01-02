import os
C={}
def case(n,main,files={}): C[n]=(main,files)
H='uses console = Console()\n\nfunc %s() {\n%s}\n'
def M(n,body,extra=''): return H%(''.join(w.title() for w in n.split('_')),body)+extra
p='    console.print("ran")\n'
def add(n,body,extra='',files={}): case(n,M(n,body,extra),files)
add('called','    console.print(answer(1))\n','\nfunc answer(given: Integer): Integer\n')
add('uncalled',p,'\nfunc answer(given: Integer): Integer\n')
add('uncalled_private',p,'\nfunc _answer()\n')
add('no_answer','    act()\n','\nfunc act()\n')
add('getter','    console.print(size)\n','\nfunc get_size(): Integer\n')
add('uncalled_getter',p,'\nfunc get_size(): Integer\n')
add('in_a_class','    var cat = Cat()\n    console.print(cat.age())\n','',{'cat.spite':'func age(): Integer\n'})
add('uncalled_in_a_class','    var cat = Cat()\n    console.print(cat.name)\n','',{'cat.spite':'var name = "Tom"\n\nfunc age(): Integer\n'})
add('class_never_used',p,'',{'cat.spite':'var name = "Tom"\n\nfunc age(): Integer\n'})
add('constructor','    var cat = Cat(3)\n    console.print("made")\n','',{'cat.spite':'func Cat(given: Integer)\n'})
add('cast_constructor','    var cat: Cat? = 3\n    console.print(cat == null)\n','',{'cat.spite':'var name = "Tom"\n\nfunc Cat(from: Integer): Cat?\n'})
add('primitive_name','    var cat = Cat()\n    console.print(cat.read())\n','',{'cat.spite':'func read(): Integer {\n    return _read_integer_at(0)\n}\n\nfunc _read_integer_at(at: Integer): Integer\n'})
add('primitive_bits','    var cat = Cat()\n    console.print(cat.read())\n','',{'cat.spite':'func read(): Integer {\n    return _bits_and(4)\n}\n\nfunc _bits_and(other: Integer): Integer\n'})
add('jumps_name','    var cat = Cat()\n    console.print(cat.read())\n','',{'cat.spite':'func read(): Boolean {\n    return _jumps_over_sleeps()\n}\n\nfunc _jumps_over_sleeps(): Boolean\n'})
add('defaults_name','    var cat = Cat()\n    console.print(cat.name)\n','',{'cat.spite':'var name = "Tom"\n\nfunc _attribute_defaults()\n'})
add('map_name','    var cat = Cat()\n    console.print(cat.name)\n    cat.map()\n','',{'cat.spite':'var name = "Tom"\n\nfunc map()\n'})
add('singleton','    console.print(keeper.age())\n','',{'keeper.spite':'singleton\n\nfunc age(): Integer\n'}); C['singleton']=(C['singleton'][0].replace('uses console','uses keeper = Keeper()\nuses console'),C['singleton'][1])
add('generic','    var box = Box<Integer>()\n    console.print(box.held())\n','',{'box.spite':'generic $item\n\nfunc held(): $item?\n'})
add('template','    var cat = Cat()\n    console.print(cat.pad_name())\n','',{'cat.spite':'var name = "Tom"\n\nfunc pad_<attribute: AttributeDeclaration>(): String\n'})
add('library_class','    console.print("abc".shouted_twice())\n','',{'spite/string.spite':'func shouted_twice(): String\n'})
add('uncalled_library_class',p,'',{'spite/string.spite':'func shouted_twice(): String\n'})
add('library_primitive','    console.print("abc".length)\n','',{'spite/integer.spite':'func _bits_and(other: Integer): Integer\n'})
add('library_private_new','    console.print("abc".length)\n','',{'spite/buffer.spite':'func _read_half_at(at: Integer): Integer\n'})
add('same_class_twice','    var cat = Cat()\n    console.print(cat.age())\n','',{'cat.spite':'func age(): Integer\n\nfunc age(): Integer {\n    return 3\n}\n'})
add('wrapper_link','    console.print(answer())\n','\n# https://example.com/\nfunc answer(): Integer\n')
add('dispose','    var cat = Cat()\n    console.print(cat.name)\n','',{'cat.spite':'var name = "Tom"\n\nfunc drop()\n'})
for n,(m,f) in C.items():
    os.makedirs(n); open(f'{n}/{n}.spite','w',newline='\n').write(m)
    for q,t in f.items():
        os.makedirs(os.path.dirname(f'{n}/{q}') or '.',exist_ok=True); open(f'{n}/{q}','w',newline='\n').write(t)
print(' '.join(C))
