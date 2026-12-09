.PHONY: setup serve build clean update llms

.DEFAULT_GOAL := serve

setup:
	bundle install

# `ruby -S jekyll` runs the jekyll binstub through the current ruby instead of
# exec'ing it directly, so a stale shebang in $GEM_HOME/bin (e.g. ruby3.2 after
# a system ruby upgrade) can't break the build.
serve:
	bundle exec ruby -S jekyll serve --livereload

build:
	bundle exec ruby -S jekyll build
	@$(MAKE) --no-print-directory llms

# llms.txt is generated from _site so it cannot drift from the published pages.
# It lives in the repo and must be committed; GitHub Pages builds with Jekyll
# alone, so nothing regenerates it server-side.
llms:
	python3 scripts/build-llms.py

clean:
	bundle exec ruby -S jekyll clean

update:
	bundle update