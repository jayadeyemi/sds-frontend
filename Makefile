.PHONY: test image debug-image test-container

IMAGE ?= sds-frontend:packaging-candidate
DEBUG_IMAGE ?= sds-frontend:packaging-debug

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

image: test
	docker build --pull --tag "$(IMAGE)" .

debug-image: test
	docker build --pull --target debug --tag "$(DEBUG_IMAGE)" .

test-container: image debug-image
	test "$$(docker image inspect "$(IMAGE)" --format '{{.Config.User}}')" = "10001:10001"
	IMAGE="$(IMAGE)" DEBUG_IMAGE="$(DEBUG_IMAGE)" tests/test_container.sh
