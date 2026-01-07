# AI Finance Assistant - Design Guidelines

## Design Approach

**Selected Approach:** Design System (Material Design 3) with Financial Dashboard Inspiration

**Reference Applications:** Robinhood (clean data visualization), Plaid (professional trustworthiness), Stripe (minimal clarity), Linear (modern typography hierarchy)

**Core Principle:** Build trust through clarity, precision, and professional restraint. This is a financial tool where users make important decisions—every element must communicate reliability and competence.

## Typography

**Font Stack:**
- Primary: Inter (Google Fonts) - headings, UI labels, buttons
- Secondary: IBM Plex Mono (Google Fonts) - numbers, data tables, code-like elements
- Body: Inter Regular/Medium for all text content

**Hierarchy:**
- Page Titles: Inter Semi-bold, 2.5rem (desktop), 2rem (mobile)
- Section Headers: Inter Medium, 1.75rem
- Card Titles: Inter Medium, 1.25rem
- Body Text: Inter Regular, 1rem, line-height 1.6
- Financial Data: IBM Plex Mono, 1.125rem (emphasize precision)
- Labels/Captions: Inter Regular, 0.875rem, text-gray-600
- Button Text: Inter Medium, 0.9375rem

## Layout System

**Spacing Primitives:** Use Tailwind units of 1, 2, 3, 4, 6, 8, 12, 16, 20 consistently

**Grid Structure:**
- Main container: max-w-7xl mx-auto px-4 md:px-6 lg:px-8
- Dashboard layout: Sidebar (w-64 fixed) + Main content area
- Card spacing: gap-6 for desktop, gap-4 for mobile
- Section padding: py-8 md:py-12

**Responsive Breakpoints:**
- Mobile: base (stack everything)
- Tablet: md: (2-column for cards, sidebar collapses to hamburger)
- Desktop: lg: (full 3-column layouts, persistent sidebar)

## Component Library

### Navigation
**Top Bar:**
- Fixed position, h-16, backdrop-blur-md with subtle border-b
- Logo left, main navigation center, user profile/settings right
- Active state: Bottom border accent (3px height)

**Sidebar (Desktop):**
- Fixed left, w-64, full-height navigation
- Icon + label for each section (Chat, Portfolio, Market, Goals)
- Active state: Background fill + left accent bar (4px width)
- Collapsible with icon-only mode (w-20)

### Chat Interface
**Layout:**
- Full-height container (h-[calc(100vh-4rem)])
- Messages area: Scrollable with pb-32 for input clearance
- Input area: Fixed bottom, backdrop-blur, elevated shadow

**Message Bubbles:**
- User messages: Align right, max-w-2xl, rounded-2xl rounded-tr-md, p-4
- Assistant messages: Align left, max-w-3xl, rounded-2xl rounded-tl-md, p-4
- Spacing: space-y-4 between messages

**Sources Section:**
- Appears below assistant messages when citations exist
- Horizontal scroll of source cards (flex overflow-x-auto)
- Each card: p-3, rounded-lg, border, min-w-[240px]
- Display: Source title, domain, snippet (2 lines truncated)

### Portfolio Dashboard
**Allocation Chart:**
- Donut chart, size: w-80 h-80 (desktop), w-64 h-64 (mobile)
- Legend: Right side on desktop, below on mobile
- Position in 2-column grid: Chart left, metrics cards right

**Holdings Table:**
- Sticky header row
- Columns: Ticker (IBM Plex Mono), Quantity, Current Price, Total Value, Gain/Loss (with color indicator)
- Row hover: Subtle background change
- Mobile: Card-based layout instead of table

**Metrics Cards:**
- Grid: grid-cols-1 md:grid-cols-2 lg:grid-cols-3, gap-4
- Card structure: p-6, rounded-xl, border
- Label: Small text-gray-600 above
- Value: Large IBM Plex Mono, 2rem
- Change indicator: Text + icon, inline below value

### Market Page
**Search Bar:**
- Prominent top placement, w-full max-w-2xl mx-auto
- Large input (h-14), rounded-full, with search icon left
- Dropdown results: Absolute positioned cards below

**Quote Display:**
- Hero card: Large ticker + company name
- Price: IBM Plex Mono, 3rem, with real-time update indicator
- Change: 1.5rem with up/down arrow and percentage
- Mini trend chart: Embedded, h-24, sparkline style

**Market Summary Grid:**
- 3-column grid of index cards (S&P 500, Nasdaq, Dow)
- Each card: Compact version of quote display
- Auto-refresh indicator (subtle pulse animation)

### Goals Planning
**Form Layout:**
- Single column, max-w-2xl centered
- Input groups with clear labels above
- Range sliders for risk appetite (visual feedback with gradient track)
- Date pickers for time horizon

**Projection Output:**
- Large results card with projected amount (IBM Plex Mono, 3rem)
- Bar chart showing growth trajectory
- Assumptions listed below (small text, expandable section)
- Educational disclaimer box: Bordered, slight background tint, p-4

### Shared Components
**Cards:**
- Base: rounded-xl, border, p-6
- Elevated: Add shadow-lg for importance
- Interactive: Add hover:shadow-xl transition

**Buttons:**
- Primary: h-11, px-6, rounded-lg, font-medium
- Secondary: Same dimensions, border variant
- Icon buttons: w-11 h-11, rounded-lg, icon centered
- Loading state: Spinner replaces text/icon

**Data Tables:**
- Striped rows (alternate subtle background)
- Sticky header with border-b-2
- Right-align numeric columns (IBM Plex Mono)
- Sort indicators in headers

**Disclaimers:**
- Fixed or sticky positioning where critical
- Bordered container, rounded-lg, p-4
- Icon (info/warning) left aligned
- Text: 0.875rem, text-gray-700

## Images

**Hero Section (Landing/Login):**
- Full-width hero: Financial growth imagery (abstract charts, upward trends, or professional workspace)
- Height: h-[60vh] on desktop, h-[40vh] on mobile
- Overlay: Dark gradient (bottom to top) for text legibility
- CTA buttons on hero: Backdrop-blur background (backdrop-blur-sm bg-white/10)

**Empty States:**
- Illustrations for empty portfolio, no chat history, no goals set
- Size: w-48 h-48, centered in container
- Style: Line art or minimal illustrations (not photographs)
- Placement: Above explanatory text and primary action button

**Onboarding/Education:**
- Small inline images (w-16 h-16) for feature callouts
- Larger (w-full max-w-md) for tutorial steps
- Style: Icons or simple diagrams, not stock photos

**No background patterns or textures** - maintain clean, data-focused aesthetic throughout dashboard areas.