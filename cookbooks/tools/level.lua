-- [Basic]{.level} etc. -> a three-segment pill icon, filled from the left by level.
-- HTML/EPUB: inline SVG (accessible name "Basic level"); PDF: \levelicon from level.tex.
local FILLED = { Entry = 0, Basic = 1, Intermediate = 2, Advanced = 3 }

local SEGMENTS = {   -- 30x10 box: a pill cut in three, with gaps so filled segments stay countable
  "M8.75 .5H5A4.5 4.5 0 0 0 5 9.5H8.75Z",
  "M11.25 .5H18.75V9.5H11.25Z",
  "M21.25 .5H25A4.5 4.5 0 0 1 25 9.5H21.25Z",
}

local function svg(word, n)
  local paths = {}
  for i, d in ipairs(SEGMENTS) do
    paths[i] = string.format('<path d="%s" fill="%s"/>', d, i <= n and "currentColor" or "none")
  end
  return string.format(
    '<span class="level" data-level="%s" title="%s level">'
    .. '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 10" role="img" aria-label="%s level" '
    .. 'stroke="currentColor" stroke-width="1"><title>%s level</title>%s</svg></span>',
    word, word, word, word, table.concat(paths))
end

function Span(el)
  if not el.classes:includes("level") then return nil end
  local word = pandoc.utils.stringify(el)
  local n = FILLED[word]
  if n == nil then
    io.stderr:write("level.lua: unknown level '" .. word .. "'\n")
    return nil
  end
  if FORMAT:match("latex") then
    return pandoc.RawInline("latex", "\\texorpdfstring{\\levelicon{" .. n .. "}}{}")
  elseif FORMAT:match("html") or FORMAT:match("epub") then
    return pandoc.RawInline("html", svg(word, n))
  end
end
