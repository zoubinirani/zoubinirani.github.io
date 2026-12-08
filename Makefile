.PHONY: setup serve build clean update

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

clean:
	bundle exec ruby -S jekyll clean

update:
	bundle update