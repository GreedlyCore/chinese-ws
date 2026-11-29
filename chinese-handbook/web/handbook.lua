local color_classes = {
  handbookCheck = "example-check",
  handbookCross = "example-cross",
  handbookException = "exception-tag",
}
for tone = 1, 5 do
  color_classes["tone" .. tone] = "pinyin-tone-" .. tone
end

function Span(span)
  local style = span.attributes.style or ""
  local class = color_classes[style:match("^color:%s*(%w+);?$")]
  if class then
    span.attributes.style = nil
    span.classes:insert(class)
    return span
  end
end

function BlockQuote(quote)
  -- The note environment puts an empty marker in its first paragraph.
  local first = quote.content[1]
  if not first or first.t ~= "Para" or #first.content ~= 1 then
    return
  end
  local marker = first.content[1]
  if marker.t == "Span" and marker.attributes.style == "color: handbookNoteMarker" then
    quote.content:remove(1)
    return pandoc.Div(quote.content, pandoc.Attr("", {"handbook-note"}, {role = "note"}))
  end
end
