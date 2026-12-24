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

# The build tools that compile the samples, from Maven Central.
MILL_VERSION := 1.4.0
MILL_SHA256  := ac428f34571e509203e2991f6d61b6de61a93dcaf484af5458a626aeb4043d81
MILL         := .tools/mill-$(MILL_VERSION)
SBT_VERSION  := 1.13.2
SBT_SHA256   := f01b20d7dd6f74bba381a069aebf9f953fe918d6e38fb21b439169e8c0ec6f49
SBT          := .tools/sbt-launch-$(SBT_VERSION).jar

.PHONY: build validate golden examples serve

validate: build $(AXE)
	python3 -I scripts/check-links.py public
	python3 -I scripts/test-check-styles.py
	python3 -I scripts/check-styles.py public
	python3 -I scripts/test-check-pages.py
	python3 -I scripts/check-pages.py public $(AXE)

# Takes the tracked pictures of every page again.
golden: build $(AXE)
	python3 -I scripts/check-pages.py public $(AXE) pictures

# Compiles and runs the published samples against Maven Central. Needs Java 17 or later.
examples: $(MILL) $(SBT)
	python3 -I scripts/check-samples.py $(MILL) $(SBT) .tools/samples

$(MILL):
	mkdir -p .tools
	curl -fsSL --proto '=https' -o $@.part \
	  https://repo1.maven.org/maven2/com/lihaoyi/mill-dist/$(MILL_VERSION)/mill-dist-$(MILL_VERSION).exe
	echo "$(MILL_SHA256)  $@.part" | sha256sum -c -
	mv $@.part $@

$(SBT):
	mkdir -p .tools
	curl -fsSL --proto '=https' -o $@.part \
	  https://repo1.maven.org/maven2/org/scala-sbt/sbt-launch/$(SBT_VERSION)/sbt-launch-$(SBT_VERSION).jar
	echo "$(SBT_SHA256)  $@.part" | sha256sum -c -
	mv $@.part $@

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
