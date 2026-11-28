/** Offline extractive demo writer. Inputs are curated educational examples. */
export const stories = [
  {topic:"Space", title:"Why sunsets on Mars look blue", source:"NASA", url:"https://science.nasa.gov/resource/blue-sunset-on-mars/", fact:"Fine dust in the Martian atmosphere lets blue light pass through more efficiently near the Sun.", tags:"#Mars #Space"},
  {topic:"Technology", title:"How Python packages reach developers", source:"Python Packaging Authority", url:"https://packaging.python.org/en/latest/tutorials/packaging-projects/", fact:"Python developers can build a distribution, upload it to a package index and install it with pip.", tags:"#Python #OpenSource"},
  {topic:"Accessibility", title:"What makes alt text useful?", source:"W3C", url:"https://www.w3.org/WAI/tutorials/images/", fact:"An image’s text alternative depends on its purpose and context. Decorative images can use an empty alt attribute.", tags:"#Accessibility #WebDesign"}
];
export function draft(story, voice) {
  const lead = {Brief: story.title.replace(/[?.]$/, '') + '.', Question: story.title.replace(/[?.]$/, '') + '?', Attributed: 'From ' + story.source + ':'};
  return [lead[voice], story.fact, story.tags, story.url].join(' ');
}
