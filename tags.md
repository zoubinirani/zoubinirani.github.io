---
layout: page
title: Tags
permalink: /tags/
---

{% capture tag_list %}
{% for tag in site.tags %}
{{ tag[1] | size | times: -1 | plus: 9999 | prepend: '0000' | slice: -4, 4 }}|{{ tag[0] }}
{% endfor %}
{% endcapture %}
{% assign sorted_tags = tag_list | strip | split: "
" | sort %}

<p class="tag-page-intro">
  Every post, grouped by topic.
</p>

<ul class="tag-index">
{% for tag in sorted_tags %}
  {% if tag == "" %}{% continue %}{% endif %}
  {% assign tag_bits = tag | split: "|" %}
  {% assign tag_name = tag_bits[1] %}
  {% assign tag_posts = site.tags[tag_name] %}
  {%- assign tag_label = tag_name | replace: '-', ' ' | capitalize -%}
  {%- case tag_name -%}
      {%- when 'ai' -%}{%- assign tag_label = 'AI' -%}
      {%- when 'finops' -%}{%- assign tag_label = 'FinOps' -%}
    {%- endcase -%}
  <li id="{{ tag_name | slugify }}">
    <a href="{{ '/tags/' | append: tag_name | append: '/' | relative_url }}">{{ tag_label }}</a>
    <span class="tag-count">{{ tag_posts.size }}</span>
  </li>
{% endfor %}
</ul>
