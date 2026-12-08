-- Pandoc Lua filter used by scripts/export_paper.sh.
--
-- Everything here is driven by structure (AST node type and CSS class), never by
-- matching prose, so editing the wording of a caption cannot break an export.
--
--   * Div.figure-box (docx)   -> wrapped in a one-cell, bordered, shaded Word table.
--                                pandoc's docx writer otherwise ignores the div, so
--                                the box would be invisible in Word.
--   * Table, all formats      -> column widths derived from cell content.
--                                Every pipe-table separator row in the paper uses the
--                                same number of dashes, which makes pandoc assign equal
--                                widths; long-text columns (Rationale, Notes) end up
--                                cramped and short numeric columns end up wasteful.
--                                docx gets content-proportional widths; html gets the
--                                default (nil) so the browser's auto layout decides.

local stringify = pandoc.utils.stringify

-- ---------------------------------------------------------------------------
-- Figure box (docx only; HTML/PDF is styled by CSS on the same class)
-- ---------------------------------------------------------------------------

local BOX_OPEN = [[<w:tbl>
<w:tblPr>
  <w:tblW w:w="5000" w:type="pct"/>
  <w:tblBorders>
    <w:top w:val="single" w:sz="12" w:space="0" w:color="2F4F6F"/>
    <w:left w:val="single" w:sz="12" w:space="0" w:color="2F4F6F"/>
    <w:bottom w:val="single" w:sz="12" w:space="0" w:color="2F4F6F"/>
    <w:right w:val="single" w:sz="12" w:space="0" w:color="2F4F6F"/>
  </w:tblBorders>
  <w:tblLayout w:type="fixed"/>
  <w:tblCellMar>
    <w:top w:w="120" w:type="dxa"/>
    <w:left w:w="160" w:type="dxa"/>
    <w:bottom w:w="120" w:type="dxa"/>
    <w:right w:w="160" w:type="dxa"/>
  </w:tblCellMar>
  <w:tblLook w:val="0000"/>
</w:tblPr>
<w:tblGrid><w:gridCol w:w="9360"/></w:tblGrid>
<w:tr>
  <w:trPr><w:cantSplit/></w:trPr>
  <w:tc>
    <w:tcPr>
      <w:tcW w:w="5000" w:type="pct"/>
      <w:shd w:val="clear" w:color="auto" w:fill="F3F6F9"/>
    </w:tcPr>]]

-- A w:tc must end with a paragraph; the box content always ends in the note
-- paragraph, so none is added here. The trailing empty paragraph keeps the
-- following block from fusing onto the box in Word.
local BOX_CLOSE = [[</w:tc></w:tr></w:tbl><w:p/>]]

function Div(div)
  if FORMAT:match("docx") and div.classes:includes("figure-box") then
    local out = pandoc.List({ pandoc.RawBlock("openxml", BOX_OPEN) })
    out:extend(div.content)
    out:insert(pandoc.RawBlock("openxml", BOX_CLOSE))
    return out
  end
end

-- ---------------------------------------------------------------------------
-- Column widths
-- ---------------------------------------------------------------------------

local MIN_WEIGHT = 7   -- characters; keeps "#"-style columns from collapsing
local MAX_WEIGHT = 40  -- characters; stops one very long cell from starving the rest.
                       -- At 60 the prose column of Tables 8 and 9 took >50% of the
                       -- grid and squeezed "Margin"/"Time" to ~0.45in in Word.

-- A table with no more than this many body rows is kept whole on one printed page.
-- Six covers every short table in the paper (Figure 1 and Tables 2-7) and leaves the
-- three genuinely long ones (Tables 1, 8, 9) free to break, since they must.
local WHOLE_PAGE_MAX_ROWS = 6

local function cell_len(cell)
  return #stringify(cell.contents)
end

local function column_weights(tbl)
  local ncols = #tbl.colspecs
  local sum, count, longest_word = {}, {}, {}
  for i = 1, ncols do sum[i], count[i], longest_word[i] = 0, 0, 0 end

  local function add_row(row)
    for i, cell in ipairs(row.cells) do
      if i <= ncols then
        sum[i] = sum[i] + cell_len(cell)
        count[i] = count[i] + 1
        for word in stringify(cell.contents):gmatch("%S+") do
          if #word > longest_word[i] then longest_word[i] = #word end
        end
      end
    end
  end

  for _, row in ipairs(tbl.head.rows) do add_row(row) end
  for _, body in ipairs(tbl.bodies) do
    for _, row in ipairs(body.body) do add_row(row) end
  end

  local weights, total = {}, 0
  for i = 1, ncols do
    local avg = count[i] > 0 and (sum[i] / count[i]) or MIN_WEIGHT
    -- Cap the average first, then apply the longest-unbreakable-word floor, so a
    -- column is never capped below the width of a word that cannot be broken.
    local w = math.max(math.min(math.max(avg, MIN_WEIGHT), MAX_WEIGHT), longest_word[i])
    weights[i] = w
    total = total + w
  end
  return weights, total
end

function Table(tbl)
  if FORMAT:match("docx") then
    local weights, total = column_weights(tbl)
    for i, spec in ipairs(tbl.colspecs) do
      spec[2] = weights[i] / total
    end
    return tbl
  elseif FORMAT:match("html") then
    -- Let the browser size columns from content.
    for _, spec in ipairs(tbl.colspecs) do
      spec[2] = nil
    end
    -- Short tables get a class the print stylesheet uses to keep them whole, so a
    -- six-row table cannot leave its header and one row stranded at a page foot.
    local rows = 0
    for _, body in ipairs(tbl.bodies) do rows = rows + #body.body end
    if rows > 0 and rows <= WHOLE_PAGE_MAX_ROWS then
      tbl.attr.classes:insert("table-whole")
    end
    return tbl
  end
end
