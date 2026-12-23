# Phase 4 Implementation: Synthesis + Verification

## Overview

Phase 4 implements the core synthesis and verification engine that produces verified dashboard items from PDF sections. Every clinical fact shown in the dashboard is mechanically verified against the source PDF.

## Architecture

### Key Components

1. **Normalization Module** (`app/verify/normalize.py`):
   - `normalize()`: Text normalization for comparison
   - Unicode normalization (NFKC)
   - Smart quote/dash replacement
   - Hyphenation line break removal
   - Whitespace normalization
   - `is_numeric_token()`: Check if token is numeric

2. **Quote Verification Module** (`app/verify/quotes.py`):
   - `verify_quote()`: Verify a quote exists on a page
   - `verify_citation()`: Verify a citation dictionary
   - `verify_citations()`: Verify multiple citations
   - Fuzzy matching with configurable threshold (default 92)
   - Neighbor page checking for split citations

3. **Numeric Verification Module** (`app/verify/numbers.py`):
   - `extract_numeric_tokens()`: Extract numbers from text
   - `verify_numeric_fidelity()`: Verify numbers in facts match source
   - `verify_table_numeric_fidelity()`: Verify table numbers
   - Supports integers, decimals, ranges, percentages

4. **Intuition Verification Module** (`app/verify/intuition.py`):
   - `verify_intuition()`: Verify AI-generated analogies
   - Checks for digits, units, drug names
   - Maximum 60 words rule
   - Checks for forbidden clinical terminology

5. **Status Calculation Module** (`app/verify/status.py`):
   - `verify_item()`: Complete item verification
   - `determine_item_status()`: Calculate overall status
   - `filter_items_by_status()`: Filter items by status
   - `create_verification_summary()`: Create verification summary

6. **Synthesis Schemas** (`app/synth/schemas.py`):
   - Pydantic models for structured output
   - `SynthesisOutput`: Complete section synthesis
   - `KeyPoint`, `TableData`, `DosageItem`, `LabValueItem`, etc.

7. **Synthesis Prompts** (`app/synth/prompts.py`):
   - `SYNTHESIS_SYSTEM_PROMPT`: System prompt for synthesis
   - `build_synthesis_prompt()`: Build section synthesis prompt
   - `build_rag_prompt()`: Build RAG question prompt
   - `build_flashcard_prompt()`: Generate flashcard prompts

8. **Synthesis Runner** (`app/synth/runner.py`):
   - `SynthesisRunner`: Main synthesis orchestration
   - `synthesize_section()`: Synthesize a section
   - `verify_items()`: Verify synthesized items
   - Batch processing for efficiency
   - Progress tracking

9. **Flashcard Generation** (`app/synth/flashcards.py`):
   - `generate_flashcards_from_items()`: Generate flashcards
   - `generate_quick_quiz_from_items()`: Generate quick quiz
   - SRS-friendly card format

## Verification Pipeline

### Step 1: Quote Verification

For each citation in an item:
1. Normalize the quote and page text
2. Check for exact substring match (score = 100)
3. If not found, try fuzzy match (default threshold: 92)
4. Check neighbor pages (±1) if not found on specified page
5. Record result with score and corrected page (if any)

### Step 2: Numeric Fidelity Check

For clinical items (dosage, lab_value, table):
1. Extract numeric tokens from the item data
2. Extract numeric tokens from the citation quote
3. Check if all item tokens exist in the quote
4. Handle ranges, decimals, percentages

### Step 3: Intuition Rules Check

For intuition items:
1. Check for digits
2. Check for clinical units (mg, mL, etc.)
3. Check for drug names
4. Check maximum 60 words
5. Reject if any rule violated

### Step 4: Determine Status

| Condition | Status |
|---|---|
| Numeric check fails | `failed` (hidden from dashboard) |
| Some quotes fail | `partial` (shown with "Check source" chip) |
| All quotes pass, numeric passes | `verified` (shown as fact) |
| Intuition rules violated | `failed` (dropped) |
| Intuition rules pass | `not_applicable` (shown in special callout) |

## Database Schema

### Items Table

```sql
create table items (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null,
  section_id uuid not null,
  kind text not null check (kind in
    ('key_point','table','dosage','lab_value','red_flag','mnemonic',
     'intuition','suggested_question')),
  tier text not null check (tier in ('source','derived','intuition')),
  high_yield boolean default false,
  payload jsonb not null,
  citations jsonb not null default '[]',
  verification_status text not null default 'pending'
    check (verification_status in ('pending','verified','partial','failed','not_applicable')),
  verification_detail jsonb default '{}'::jsonb,
  ordinal int default 0
);
```

### Status Values

- `pending`: Not yet verified
- `verified`: All checks passed
- `partial`: Some checks passed (some citations failed)
- `failed`: Failed verification (hidden from UI)
- `not_applicable`: N/A for intuition items

## Synthesis Flow

1. **Section Selection**: Worker claims section synthesis job
2. **Page Extraction**: Get pages for the section
3. **Chunking**: Split section into manageable chunks
4. **Batch Processing**: Process chunks in batches (default 8 pages/batch)
5. **Gemini Call**: Send batch to Gemini with structured output
6. **Parse Response**: Convert JSON to SynthesisOutput model
7. **Convert to Items**: Transform output to database items
8. **Verification**: Run verification pipeline on each item
9. **Filter**: Drop failed items
10. **Persistence**: Save verified items to database
11. **Progress Update**: Update job progress
12. **Section Completion**: Mark section as done

## Configuration

### Environment Variables

```bash
# Synthesis batch size
SYNTH_PAGES_PER_CALL=8

# Quote matching threshold
QUOTE_MATCH_THRESHOLD=92

# Gemini models
GEMINI_MODEL_SYNTH=gemini-3.8-flash
GEMINI_MODEL_FAST=gemini-3.5-flash-lite
```

## Testing

### Unit Tests

```bash
cd worker
python -m pytest tests/test_verify.py -v
python -m pytest tests/test_synthesis.py -v
```

### Integration Tests

1. Synthesize a known PDF section
2. Verify quote matching works correctly
3. Verify numeric fidelity checks
4. Verify intuition rules
5. Check verification status assignment

## Files Created

```
worker/app/verify/__init__.py
worker/app/verify/normalize.py
worker/app/verify/quotes.py
worker/app/verify/numbers.py
worker/app/verify/intuition.py
worker/app/verify/status.py
worker/app/synth/__init__.py
worker/app/synth/schemas.py
worker/app/synth/prompts.py
worker/app/synth/runner.py
worker/app/synth/flashcards.py
docs/phase4-implementation.md
```

## Acceptance Criteria (Phase 4)

- [x] Verification layer with quote matching
- [x] Numeric fidelity verification
- [x] Intuition rules enforcement
- [x] Item status determination
- [x] Synthesis engine with Gemini structured output
- [x] Batch processing for efficiency
- [x] Progress tracking
- [x] Flashcard generation
- [x] Verification summary statistics
- [x] Failed items hidden from dashboard
- [x] Partial items shown with warning
- [x] Intuition items in separate callout

## Known Issues

1. **PDF Download**: Currently mocked - needs actual Supabase storage integration
2. **Gemini Connection**: Requires GEMINI_API_KEY environment variable
3. **Token Estimation**: Simple 4 chars per token - can be improved
4. **Fuzzy Matching**: RapidFuzz is used but could add more sophisticated methods
5. **Page Range**: Citations with page ranges need special handling

## Next Steps (Phase 5)

1. **Dashboard UI**: Build the Topic Master Dashboard
2. **Section Cards**: Implement section display components
3. **Clinical Tables**: Implement table rendering
4. **Dosage Sheets**: Implement dosage display
5. **Source Drawer**: Implement source citation drawer
6. **High-Yield Toggle**: Implement toggle for high-yield items