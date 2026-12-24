# taihei.dev, built with one pinned Hugo. `make validate` is what CI runs.

HUGO_VERSION := 0.169.0
# From hugo_$(HUGO_VERSION)_checksums.txt of the release on github.com/gohugoio/hugo.
HUGO_SHA256_linux-amd64 := 2d2f0bfe357d8cb4cec02f6bb28a3bff34978c8dda44b618029c5eb9d66765a7
HUGO_SHA256_linux-arm64 := ddadaaccbf437e3d39c33140b80c2180c4f46d027d16b7716c1282ea2e14e00c

PLATFORM := $(shell uname -s | tr A-Z a-z)-$(subst aarch64,arm64,$(subst x86_64,amd64,$(shell uname -m)))
HUGO_TAR := hugo_$(HUGO_VERSION)_$(PLATFORM).tar.gz
TOOLS    := .tools/hugo-$(HUGO_VERSION)
# On a platform without a pinned tarball (macOS), install Hugo $(HUGO_VERSION) and pass HUGO=hugo;
# the version is checked either way. Only the pinned download is a make target.
HUGO     ?= $(TOOLS)/hugo

# The accessibility tool of the browser test, from Maven Central. It is under MPL 2.0: a tool of the
# tests, never committed and never part of the site.
AXE_VERSION := 4.14.0
AXE_SHA256  := e1d1928ac54c649bb8ff7c476085ce7d0c3b1da4d71e17d0ede1fd92ab503bf8
AXE         := .tools/axe-core-$(AXE_VERSION).jar

.PHONY: build validate golden serve

validate: build $(AXE)
	python3 -I scripts/check-links.py public
	! grep -rli togaf public
	python3 -I scripts/test-check-styles.py
	python3 -I scripts/check-styles.py public
	python3 -I scripts/test-check-pages.py
	python3 -I scripts/check-pages.py public $(AXE)

# Takes the tracked pictures of every page again.
golden: build $(AXE)
	python3 -I scripts/check-pages.py public $(AXE) pictures

$(AXE):
	mkdir -p .tools
	curl -fsSL --proto '=https' -o $@.part \
	  https://repo1.maven.org/maven2/org/webjars/npm/axe-core/$(AXE_VERSION)/axe-core-$(AXE_VERSION).jar
	echo "$(AXE_SHA256)  $@.part" | sha256sum -c -
	mv $@.part $@

build: $(filter $(TOOLS)/hugo,$(HUGO))
	@$(HUGO) version | grep -q '^hugo v$(subst .,\.,$(HUGO_VERSION))[-+ ]' \
	  || { echo "Hugo $(HUGO_VERSION) is required, $(HUGO) is: $$($(HUGO) version)"; exit 1; }
	$(HUGO) --gc --cleanDestinationDir --panicOnWarning --destination public

serve: $(filter $(TOOLS)/hugo,$(HUGO))
	$(HUGO) server

$(TOOLS)/hugo:
	@test -n "$(HUGO_SHA256_$(PLATFORM))" \
	  || { echo "No pinned Hugo for $(PLATFORM): install Hugo $(HUGO_VERSION) and run make HUGO=hugo"; exit 1; }
	mkdir -p $(TOOLS)
	curl -fsSL --proto '=https' -o $(TOOLS)/$(HUGO_TAR) \
	  https://github.com/gohugoio/hugo/releases/download/v$(HUGO_VERSION)/$(HUGO_TAR)
	echo "$(HUGO_SHA256_$(PLATFORM))  $(TOOLS)/$(HUGO_TAR)" | sha256sum -c -
	tar -xzf $(TOOLS)/$(HUGO_TAR) -C $(TOOLS) hugo
	rm $(TOOLS)/$(HUGO_TAR)
