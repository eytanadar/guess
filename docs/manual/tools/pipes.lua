-- A | inside code in a table cell must be written \| (or it ends the cell), and pandoc keeps
-- the backslash in the code: drop it, so `a \| b` shows (and copies) as a | b.
function Code(c)
  c.text = c.text:gsub("\\|", "|")
  return c
end
