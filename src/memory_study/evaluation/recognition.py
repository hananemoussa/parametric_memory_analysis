"""Predeclared parsing of unambiguous option selections, independent of gold."""
import re
def selected_option(raw,options):
 text=raw.strip();text=re.sub(r'^(?:answer|option)\s*:\s*','',text,flags=re.I)
 if text in [chr(65+i) for i in range(len(options))]:return ord(text)-65
 matches=[i for i,o in enumerate(options) if text.casefold()==o.casefold()]
 if len(matches)==1:return matches[0]
 m=re.fullmatch(r'([A-H])[.)](?:\s+(.+))?',text,flags=re.S)
 if m and ord(m[1])-65<len(options):
  i=ord(m[1])-65
  if m[2] is None or m[2].strip().casefold()==options[i].casefold():return i
 return None
