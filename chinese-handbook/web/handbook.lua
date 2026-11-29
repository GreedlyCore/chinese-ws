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

local block_attributes = {
  ["color: handbookNoteMarker"] = pandoc.Attr("", {"handbook-note"}, {role = "note"}),
  ["color: handbookFormulaMarker"] = pandoc.Attr("", {"grammar-formula"}),
}

function BlockQuote(quote)
  -- The web macros mark each callout with an empty first paragraph.
  local first = quote.content[1]
  if not first or first.t ~= "Para" or #first.content ~= 1 then
    return
  end
  local marker = first.content[1]
  local attributes = marker.t == "Span" and block_attributes[marker.attributes.style]
  if attributes then
    quote.content:remove(1)
    return pandoc.Div(quote.content, attributes)
  end
end
