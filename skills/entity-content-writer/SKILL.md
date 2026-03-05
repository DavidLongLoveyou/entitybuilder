---
name: entity-content-writer
description: Creates SEO-optimized, platform-adaptive content for entity and backlink building incorporating NAP and Koray's SEO Rules.
---

# Entity Content Writer Skill

This skill allows the agent to generate highly contextual, platform-adaptive text designed specifically for Entity SEO and Link Building across web 2.0, forums, profiles, and comment sections.

## 1. Core Principles

- **Platform-Adaptive Voice:** 
  - **Medium/Blogger:** Long-form, authoritative, deep-dive articles.
  - **Forum/Reddit:** Conversational, helpful, answering specific niche questions.
  - **Profile Bio:** Concise, highlighting brand name, tagline, and expertise.
  - **Comment:** Short, contributing value to the parent content before dropping a link.

- **Koray's SEO Rules (Entity Optimization):**
  - **Direct Answer First:** Get straight to the point in the first paragraph.
  - **Dense Entity Usage:** Use synonyms, LSI keywords, and related entities (e.g., if writing about "prop trading", mention "funded accounts", "drawdown limits", "evaluation phase").
  - **Numeric Values:** Include specific data, numbers, or metrics to increase trustworthiness.
  - **Clear Structure:** Use bullet points, bold text for key entities, and H2/H3 tags.

- **Natural Footprint (Anti-Detection):**
  - **NAP Injection:** Incorporate Name, Address, Phone casually (e.g., "If you're ever in [City], our team at [Name]...").
  - **Anchor Text Rotation:** 
    - 70% Branded (e.g., "PropMason", "PropMason Trading")
    - 20% URL Naked (e.g., "https://propmason.com")
    - 10% Generic/Contextual (e.g., "this funded trader program", "click here")

## 2. Generating Content

When tasked to generate content for a specific site, the agent must:

1. **Read Constraints:** Understand the niche info, keywords, and NAP from the project config.
2. **Determine Site Type:** Is this a blog post, a forum thread, or a comment? (Use insights from the Site Structure Analysis).
3. **Formulate Prompt:** Generate an internal prompt based on the site type and generic rules.
4. **Output Format:** Save the raw content text or markdown into `projects/{project_name}/content/{site_name}-{type}.md`.

## 3. Template Prompts per Site Type

### Blog Post (Web 2.0)
"Write a 600-800 word article about [Niche Topic]. Start with a direct answer. Include numeric data. Naturally weave in the brand name [Brand] and a link to [Money Site URL] using anchor text [Chosen Anchor]. Ensure high entity density regarding [Niche Keywords]."

### Forum Thread/Reply
"Write a helpful forum response answering a common question about [Niche Topic]. Tone should be casual and peer-to-peer. Recommend [Brand] as a viable solution, linking to [Money Site URL] with anchor text [Chosen Anchor]. Keep it under 150 words."

### Profile Bio
"Write a professional 100-word bio for [Brand]. Highlight expertise in [Niche]. Include the address [Address] or phone [Phone] naturally. Target URL is [Money Site URL]."

## 4. Execution Flow
1. Fetch Project Config (`NAP`, `Niche Info`).
2. Identify Target Platform (`Context Reader`).
3. Select Template & Anchor Text Strategy.
4. Generate Content.
5. Provide content to Browser Agent for posting.
