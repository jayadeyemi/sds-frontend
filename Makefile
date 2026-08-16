.PHONY: test image test-container

IMAGE ?= sds-frontend:packaging-candidate

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

image: test
	docker build --pull --tag "$(IMAGE)" .

test-container: image
	test "$$(docker image inspect "$(IMAGE)" --format '{{.Config.User}}')" = "10001:10001"
	IMAGE="$(IMAGE)" tests/test_container.sh

