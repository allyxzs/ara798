.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara798 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara798 demo

grafico:
	./bin/ara798 grafico assets/grafico.svg

serve:
	./bin/ara798 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara798 grafico /tmp/ara798-grafico-check.svg
	diff assets/grafico.svg /tmp/ara798-grafico-check.svg
	./bin/ara798 demo > /dev/null
	./bin/ara798 analisar exemplo/simbolos.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
