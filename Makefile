.PHONY: test image debug-image test-container

IMAGE ?= sds-frontend:packaging-candidate
DEBUG_IMAGE ?= sds-frontend:packaging-debug
SOURCE_REVISION ?= $(shell git rev-parse HEAD)
SOURCE_DATE_EPOCH ?= $(shell git show -s --format=%ct "$(SOURCE_REVISION)")
BUILD_ARGS = --build-arg "SOURCE_REVISION=$(SOURCE_REVISION)" --build-arg "SOURCE_DATE_EPOCH=$(SOURCE_DATE_EPOCH)"

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

image: test
	docker build --pull $(BUILD_ARGS) --tag "$(IMAGE)" .

debug-image: test
	docker build --pull $(BUILD_ARGS) --target debug --tag "$(DEBUG_IMAGE)" .

test-container: image debug-image
	test "$$(docker image inspect "$(IMAGE)" --format '{{.Config.User}}')" = "10001:10001"
	IMAGE="$(IMAGE)" DEBUG_IMAGE="$(DEBUG_IMAGE)" tests/test_container.sh
