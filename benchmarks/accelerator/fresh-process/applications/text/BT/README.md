# Auditing gallery markup

A template migration checks a static HTML export of artwork cards. Each
article has a kind, layout, work identifier and title. An edition appears
with probability two thirds. The last card can be cut mid-tag.

Searches target adjacent kind and layout attributes (30%), individual
fields or prefixes (30%), work identifiers (20%) or markup and whitespace
(20%). The first three groups share the `data-gallery-` prefix. A retired
carousel layout supplies absent searches. Four indentation spaces contain
three overlapping pairs.

One fifth of requests deliberately scan the entire export. Others trim
up to a quarter from each end independently. This ASCII model omits
irregular nesting and binary content.
