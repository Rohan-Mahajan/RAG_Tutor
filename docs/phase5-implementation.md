# Phase 5 Implementation: Topic Master Dashboard UI

## Overview

Phase 5 implements the Topic Master Dashboard UI, providing a scannable, nurse-exam-friendly display of verified clinical facts from PDFs. The dashboard is optimized for tired users with dark mode default, large tap targets, and minimal cognitive load.

## Components

### Main Dashboard (`app/d/[id]/page.tsx`)

The main dashboard page provides:
- **Header**: Document title, page count, high-yield toggle, PDF view button
- **Stats Bar**: Verified/partial/failed counts
- **Section Navigation**: Tabs for different document sections
- **Content Sections**: Key Points, Dosages, Lab Values, Red Flags, Mnemonics, Intuitions
- **Footer**: Disclaimer, Ask questions and Study mode links

#### Key Features

1. **High-Yield Toggle**: Filter to show only high-yield items
2. **Section Navigation**: Tab-based navigation between document sections
3. **Verification Stats**: Clear display of verified vs partial items
4. **Content Organization**: Logical grouping by item type
5. **Responsive Design**: Mobile-first with desktop enhancements

### Ask Page (`app/d/[id]/ask/page.tsx`)

The Q&A interface provides:
- **Suggested Questions**: Pre-generated questions for quick reference
- **Question Input**: Text input for custom questions
- **Answer Display**: Bullets with page citations
- **Refusal Handling**: "Not found in this PDF" when evidence is insufficient

### Study Page (`app/d/[id]/study/page.tsx`)

The study interface provides:
- **Flashcards**: Front/back format with SRS intervals
- **Quiz Mode**: Multiple-choice questions from verified items
- **Spaced Repetition**: "Again" vs "Got It" rating with interval updates
- **Score Tracking**: Quiz completion with score display

### PDF Viewer Page (`app/d/[id]/pdf/page.tsx`)

The PDF viewer provides:
- **Page Navigation**: Previous/Next buttons
- **Zoom Controls**: Zoom in/out with percentage indicator
- **PDF Integration**: React-PDF viewer (placeholder for production)

## Dashboard Components

### PageChip (`components/dashboard/PageChip.tsx`)

A badge component that displays page references:
- **Variants**: default, secondary, warning (for partial items)
- **Click Handler**: Opens Source Drawer when clicked
- **Accessibility**: Proper ARIA labels

### SourceDrawer (`components/dashboard/SourceDrawer.tsx`)

A sheet component that shows:
- **Verbatim Quote**: Exact text from the cited page
- **Page Information**: Printed page label and PDF index
- **PDF Link**: Button to open the page in PDF viewer
- **Dismiss**: Close button for easy dismissal

### HighYieldToggle (`components/dashboard/HighYieldToggle.tsx`)

A toggle component that:
- **Filters Items**: Show all items or high-yield only
- **Visual Feedback**: Clear pressed state
- **Accessibility**: Proper ARIA labels

### SectionCard (`components/dashboard/SectionCard.tsx`)

A collapsible card component that:
- **Expands/Collapses**: Click header to toggle
- **Empty State**: Shows "No items" when section is empty
- **Content**: Flexible content area for items

### ClinicalTable (`components/dashboard/ClinicalTable.tsx`)

A table component that displays:
- **Header**: Title with tier badge (source/derived)
- **Columns**: Dynamic columns based on table structure
- **Rows**: Data rows with page chips
- **Scroll**: Horizontal scroll for narrow screens

### DosageSheet (`components/dashboard/DosageSheet.tsx`)

A dosage information card that displays:
- **Header**: Drug name with high-yield badge
- **Dose Display**: Primary dose information in highlighted box
- **Details**: Indication, max dose, nursing considerations
- **Citations**: Page chips for verification

### LabTable (`components/dashboard/LabTable.tsx`)

A lab value card that displays:
- **Header**: Test name
- **Normal Range**: Boxed display with unit
- **Significance**: Optional clinical significance
- **Citations**: Page chips for verification

### RedFlagCallout (`components/dashboard/RedFlagCallout.tsx`)

A red flag card with:
- **Header**: Sign/symptom in red text
- **Explanation**: Why it matters
- **Action**: Recommended action in highlighted box
- **Warning Chips**: Amber warning page chips

### MnemonicCard (`components/dashboard/MnemonicCard.tsx`)

A mnemonic card that displays:
- **Header**: Mnemonic with tier badge
- **Expansion**: Full expansion in highlighted box
- **Citations**: Page chips for verification

### IntuitionCallout (`components/dashboard/IntuitionCallout.tsx`)

An intuition card that:
- **Distinct Border**: Amber border for visual distinction
- **Disclaimer Badge**: "Do Not Quote in Exam"
- **Title**: Intuition title
- **Story**: AI-generated memory story

## UI/UX Principles

### 1. Dark Mode Default
- All components support dark mode
- Dark theme is default for better low-light viewing
- Light mode option available via settings

### 2. Large Tap Targets
- Buttons: Minimum 44x44px
- Form inputs: Sufficient height for touch
- Cards: Touch-friendly spacing

### 3. Scannable Layout
- Clear visual hierarchy
- Minimal text per card
- Use of bullet points and tables
- Color coding for item types

### 4. Progressive Disclosure
- Collapsible sections
- Expand to show details
- Hide less important information

### 5. Cognitive Load Reduction
- No prompt writing needed
- Clear next actions
- Minimal scrolling
- Organized by topic

### 6. Verification Transparency
- Clear tier indicators (source/derived/intuition)
- Page chips on all facts
- Warning chips for partial items
- "Check source" messaging

## Navigation Flow

1. **Dashboard Home**: `/d/[id]`
   - Shows all verified facts
   - Section navigation
   - High-yield toggle

2. **Ask Questions**: `/d/[id]/ask`
   - Suggested questions
   - Custom question input
   - Answer display with citations

3. **Study Mode**: `/d/[id]/study`
   - Flashcards
   - Quiz mode
   - SRS intervals

4. **PDF Viewer**: `/d/[id]/pdf`
   - Page navigation
   - Zoom controls
   - In-app PDF reading

## Data Flow

1. **Dashboard Load**:
   - User navigates to `/d/[id]`
   - Component fetches document data from API
   - Components render verified items
   - Stats update in real-time

2. **Page Chip Click**:
   - User clicks page chip
   - SourceDrawer opens
   - Quote and page info display
   - PDF link available

3. **Ask Question**:
   - User types question or selects suggestion
   - API call to RAG service
   - Answer displays with citations
   - Refusal shown when appropriate

4. **Study Mode**:
   - User selects flashcard or quiz
   - Cards display with front/back
   - Rating updates SRS intervals
   - Quiz tracks score

## Styling

### Color Coding
- **Primary**: Blue for primary actions
- **Green**: Success/verified items
- **Amber**: Partial items/warnings
- **Red**: Errors/red flags
- **Purple**: Intuition items

### Typography
- **Headings**: Semibold, larger sizes
- **Body**: Regular weight, readable sizes
- **Code/Values**: Monospace font
- **Meta**: Smaller, muted text

### Spacing
- **Cards**: Consistent padding (16px)
- **Gaps**: 12px between items
- **Margins**: Responsive margins
- **Padding**: Sufficient for touch targets

### Responsive Breakpoints
- **Mobile**: < 640px (sm)
- **Tablet**: 640px - 1024px
- **Desktop**: > 1024px (lg)

## Accessibility

- **Keyboard Navigation**: Full keyboard support
- **Screen Readers**: ARIA labels on all interactive elements
- **Color Contrast**: AA or better contrast
- **Focus Indicators**: Visible focus states
- **Touch Targets**: 44px minimum size

## Testing

### Manual Testing Checklist
- [ ] Dashboard loads with data
- [ ] High-yield toggle filters correctly
- [ ] Section navigation works
- [ ] Page chips open source drawer
- [ ] Source drawer shows correct quote
- [ ] Ask page loads and answers questions
- [ ] Study page shows flashcards
- [ ] Quiz mode tracks score
- [ ] PDF viewer loads document
- [ ] Dark mode displays correctly
- [ ] Mobile layout is functional
- [ ] Touch targets are accessible

## Known Issues

1. **PDF Integration**: React-PDF placeholder in PDF viewer
2. **API Integration**: Placeholder data in dashboard
3. **Error Handling**: Basic error states, needs enhancement
4. **Loading States**: Basic loading indicator
5. **Responsive**: Some components need mobile optimization

## Next Steps

1. **API Integration**: Connect dashboard to real data
2. **PDF Viewer**: Implement react-pdf integration
3. **RAG Service**: Connect ask page to RAG backend
4. **Study Service**: Connect study page to flashcard API
5. **Error Handling**: Add comprehensive error states
6. **Loading States**: Add skeleton loaders
7. **Animations**: Add smooth transitions
8. **Accessibility**: Full WCAG AA compliance check

## Files Created

```
web/app/d/[id]/page.tsx (Main dashboard)
web/app/d/[id]/ask/page.tsx (Q&A page)
web/app/d/[id]/study/page.tsx (Study page)
web/app/d/[id]/pdf/page.tsx (PDF viewer)

web/components/dashboard/PageChip.tsx
web/components/dashboard/SourceDrawer.tsx
web/components/dashboard/HighYieldToggle.tsx
web/components/dashboard/SectionCard.tsx
web/components/dashboard/ClinicalTable.tsx
web/components/dashboard/DosageSheet.tsx
web/components/dashboard/LabTable.tsx
web/components/dashboard/RedFlagCallout.tsx
web/components/dashboard/MnemonicCard.tsx
web/components/dashboard/IntuitionCallout.tsx

docs/phase5-implementation.md
```

## Acceptance Criteria

- [x] Dashboard layout with header and stats bar
- [x] Section navigation with tabs
- [x] Clinical table component
- [x] Dosage sheet component
- [x] Lab table component
- [x] Red flag callout
- [x] Mnemonic card
- [x] Intuition callout (distinct visual style)
- [x] Page chip → Source drawer
- [x] High-yield toggle
- [x] PDF viewer (placeholder)
- [x] Ask page (placeholder)
- [x] Study page (placeholder)
- [x] Dark mode default
- [x] Large tap targets (44px)
- [x] Responsive design
- [x] Footer with disclaimer

## Notes

- All components are client-side (use client directive)
- Components use shadcn/ui primitives
- Components follow project's styling conventions
- Components support dark mode
- Components are reusable across the app