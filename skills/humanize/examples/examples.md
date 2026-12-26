# Examples

Finished results that follow this skill, in English, Spanish and Chinese. Each rewrite keeps the facts and claims of its input, along with the author's emoji and structure, and changes the stock wording around them. Where a claim is worded the way the checker flags ("a testament to", "a turning point", "具有里程碑意义", "彰显"), the rewrite keeps the author's words and the checker still reports them (for review when it is given the original); that is deliberate. In a real reply, one line after the text names wording kept for that reason; the examples show the rewritten text only. The repository's test suite checks each pair against a list of the input's claims, but it can't show that an agent will produce the same result. Copyright © 2026 nudarofficial, CC BY-SA 4.0 (see LICENSE).

## Rewrite: formal paragraph (English)

Input:

> The Burj Khalifa, standing at 828 metres, serves as a testament to Dubai's ambitious vision, symbolizing its rapid transformation. Completed in 2010, it plays a pivotal role in the city's tourism landscape, attracting millions of visitors annually.

Output:

> The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. It symbolizes Dubai's rapid transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism, and it draws millions of visitors each year.

## Rewrite: social post (English)

Input:

> I’m thrilled to share that I’ve completed the Adobe Digital Marketing certificate — a pivotal milestone in my journey. 🚀
>
> This program wasn't just about tools; it was about mindset. It underscored the importance of data-driven storytelling, highlighting how brands can foster meaningful connections. Additionally, I gained valuable insights into SEO, social media, and analytics.
>
> - **Strategy:** Learning to align content with audience needs.
> - **Analytics:** Turning data into decisions.
>
> Despite its challenges, this journey has been transformative. Here's the thing: marketing is no longer about reach. It's about resonance, rather than raw numbers.
>
> In conclusion, I hope this helps anyone considering the course! Let me know if you'd like a more detailed breakdown.

Output:

> I'm thrilled to have finished the Adobe Digital Marketing certificate, a pivotal milestone in my journey. 🚀
>
> The program was about more than tools: it was about mindset. It showed me how much data-driven storytelling matters and how brands can build meaningful connections. I also gained valuable insights into SEO, social media and analytics.
>
> - Strategy: Learning to align content with audience needs.
> - Analytics: Turning data into decisions.
>
> It had challenges. Still, this journey has transformed me. Marketing is no longer about reach. It's about resonance rather than raw numbers.
>
> If you're considering the course, I hope this is useful to you. Let me know if you'd like a fuller breakdown.

## Rewrite: marketing copy (English)

Input:

> Introducing AstroLens — a game-changing app that seamlessly unlocks the wonders of the night sky! With over 10,000 stars in its catalog and offline mode, AstroLens elevates your stargazing experience.

Output:

> Introducing AstroLens, a game-changing app that opens up the wonders of the night sky seamlessly. With more than 10,000 stars in its catalog and an offline mode, AstroLens lifts your stargazing experience.

## Rewrite: email (English)

Input:

> I hope this email finds you well. I wanted to reach out to delve into the possibility of collaborating on the Ramadan campaign. Please let me know if you'd like a more detailed breakdown. Certainly, I'm happy to help with any questions.

Output:

> I hope this email finds you well. I'd like to talk about the possibility of working together on the Ramadan campaign. Let me know if you'd like a fuller breakdown. I'm glad to answer any questions.

## Write: caption from given facts (English)

Input:

> Write an Instagram caption for my astronomy page. Photo: Saturn through my 8-inch Dobsonian from Al Qudra, 20 November. Keep it short.

Output:

> Saturn from Al Qudra on 20 November, through my 8-inch Dobsonian.

## Rewrite: social post (Spanish)

Input:

> ¡Estoy emocionado de compartir que terminé el curso de Marketing Digital de Adobe! 🚀 Este programa no solo me enseñó herramientas, sino también una nueva forma de pensar. Cabe destacar que el módulo de analítica jugó un papel fundamental en mi aprendizaje. En conclusión, espero que esto te sea útil si estás pensando en hacer el curso.

Output:

> Terminé el curso de Marketing Digital de Adobe y estoy emocionado. 🚀 Este programa me enseñó herramientas y también una nueva forma de pensar. El módulo de analítica fue fundamental en mi aprendizaje. Si estás pensando en hacer el curso, ojalá esto te sea útil.

## Rewrite: formal sentence (Spanish)

Input:

> La Universidad de Sharjah, fundada en 1997, se erige como un verdadero testimonio de la visión educativa del emirato, desempeñando un papel crucial en el panorama académico de la región.

Output:

> La Universidad de Sharjah, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato. El papel de la universidad en el panorama académico de la región es crucial.

## Review: social post (Spanish)

Input: the Spanish social post above.

Output:

- "Cabe destacar que": filler that announces a point instead of making it, medium.
- "jugó un papel fundamental": inflated importance, medium.
- "no solo me enseñó herramientas, sino también": the "not only X but also Y" frame, medium.
- "En conclusión, espero que esto te sea útil": chatbot sign-off after a wrap-up opener (people write it to readers too), medium.
- The rocket emoji: a social-post habit, weak.

This shows several signs common in AI text; that doesn't show who wrote it.

## Rewrite: social post (Chinese)

Input:

> 🚀 在当今这个快速发展的时代，学习新技能显得尤为重要！我终于完成了 Adobe 数字营销课程。值得注意的是，数据分析模块在我的学习中发挥着至关重要的作用，为我的职业规划注入了新的活力。这不仅仅是一门课程，更是一次思维方式的深刻变革。总而言之，希望以上内容对你有所帮助！

Output:

> 🚀 在这个发展很快的时代，学习新技能尤为重要。我终于完成了 Adobe 数字营销课程。数据分析模块在我的学习中至关重要，为我的职业规划注入了新的活力。这超出了一门课程的范围。这是一次思维方式的深刻变革。希望对你有用。

## Rewrite: formal sentence (Chinese)

Input:

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中扮演着举足轻重的角色，彰显了百年名校的深厚底蕴。

Output:

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。

## Review: social post (Chinese)

Input: the Chinese social post above.

Output:

- "值得注意的是": filler that announces a point instead of making it, medium.
- "发挥着至关重要的作用", "注入了新的活力": inflated significance, medium.
- "这不仅仅是一门课程，更是一次思维方式的深刻变革": the "不仅仅是……更是" frame, medium.
- "在当今这个快速发展的时代": template opener, medium.
- "总而言之，希望以上内容对你有所帮助": chatbot sign-off after a wrap-up opener (people write it to readers too), medium.
- The rocket emoji: a social-post habit, weak.

This shows several signs common in AI text; that doesn't show who wrote it.

## Review: social post (English)

Input: the social post from the second example above.

Output:

- "a pivotal milestone in my journey": inflated importance and AI vocabulary, medium.
- "wasn't just about tools; it was about mindset": negative parallelism, medium.
- "highlighting how brands can foster meaningful connections": shallow "-ing" tail with stock vocabulary, medium.
- "Here's the thing:": stock social-media hook, medium.
- "It underscored the importance of data-driven storytelling" and "Additionally, I gained valuable insights": inflated importance and AI vocabulary, medium.
- "rather than raw numbers": the reversed "Y rather than X" frame, medium.
- "Despite its challenges, this journey has been transformative": the challenges formula, medium.
- The bold labels on the "Strategy" and "Analytics" bullets: a formatting habit, medium.
- "In conclusion, I hope this helps": chatbot sign-off after a wrap-up opener (people write it to readers too), medium.
- "Let me know if you'd like a more detailed breakdown": chatbot-style offer (people write it to readers too), medium.
- The em dash, the curly apostrophes and the rocket emoji: formatting habits, weak.

This shows several signs common in AI text; that doesn't show who wrote it.

## A complete rewrite reply

The text comes first, then only the lines that apply. Input: "It is worth noting that studies show our library is a testament to the town. It opened in 1962."

> Studies show our library is a testament to the town. It opened in 1962.
>
> No source is named for "our library is a testament to the town". I kept "a testament to the town" because it carries your claim ("does the town credit" would be weaker); a concrete fact, or your permission to use the weaker wording, would let me change it.

## Reviews with little or nothing to report

Input: "Honestly, the demo went fine — we fixed the login bug the night before."

- The em dash: a formatting habit, weak.

One weak sign; not enough to tell, and it doesn't show who wrote it.

Input: "The demo went fine. We fixed the login bug the night before."

I don't see signs of AI writing here. That doesn't show who wrote it.
