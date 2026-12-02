local color_classes = {
  handbookCheck = "example-check",
  handbookCross = "example-cross",
  handbookCorrect = "example-correct",
  handbookIncorrect = "example-incorrect",
  handbookException = "exception-tag",
}
for tone = 1, 5 do
  color_classes["tone" .. tone] = "pinyin-tone-" .. tone
end

local graph_words = {}
for word, encoded in (os.getenv("HANDBOOK_GRAPH_WORDS") or ""):gmatch("([^\t\n]+)\t([^\n]+)") do
  graph_words[word] = encoded
end

local appendix = os.getenv("HANDBOOK_APPENDIX") or ""
local appendix_subsection = 0

function Header(header)
  if appendix ~= "" and header.level <= 2 and not header.classes:includes("unnumbered") then
    local number = appendix
    if header.level == 2 then
      appendix_subsection = appendix_subsection + 1
      number = appendix .. "." .. appendix_subsection
    end
    header.content:insert(1, pandoc.Space())
    header.content:insert(1, pandoc.Span(number, pandoc.Attr("", {"header-section-number"})))
    header.classes:insert("unnumbered")
  end
  -- The PDF uses secnumdepth=2: number chapters and subsections only.
  if header.level > 2 and not header.classes:includes("unnumbered") then
    header.classes:insert("unnumbered")
  end
  return header
end

function Span(span)
  local style = span.attributes.style or ""
  if style == "color: handbookWord" then
    local word = pandoc.utils.stringify(span)
    local encoded = graph_words[word]
    if encoded then
      local attr = pandoc.Attr("", {"graph-word"}, {lang = "zh"})
      return pandoc.Link(span.content, "../?word=" .. encoded, "Explore " .. word .. " in the Hanzi graph", attr)
    end
    return span.content
  end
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

return {
  {Meta = function(meta)
    appendix = pandoc.utils.stringify(meta["handbook-appendix"] or "")
  end},
  {Header = Header, Span = Span, BlockQuote = BlockQuote},
}
