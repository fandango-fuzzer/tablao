<start>  ::= b'\x9a' <count> <items>
<count>  ::= <byte> <byte> <byte> <byte>
<items>  ::= <elem>{0,200}
<elem>   ::= rb'[\x00-\x17]'
where <count> == len(bytes(<items>)).to_bytes(4, 'big')
