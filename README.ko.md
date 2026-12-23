# detection-templates

`{{placeholder}}` 변수를 가진 탐지 규칙 템플릿 — Sigma, Splunk SPL, Defender XDR KQL, Elastic EQL, Suricata, YARA. 규칙을 한 번 작성하고 어떤 지표 세트나 위협 보고서에도 렌더링하세요.

언어: [English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

## 내용

| 경로 | 용도 |
| --- | --- |
| `dtpl/templates.json` | 매니페스트: 템플릿 id, 종류, 경로, 제목, 선언 변수(필수/기본값) |
| `dtpl/templates/sigma/*.yml` | Sigma 템플릿(서비스 이미지 경로, Run 키, Defender 제외) |
| `dtpl/templates/splunk/*.spl` | Splunk 검색 템플릿 |
| `dtpl/templates/defender_xdr/*.kql` | Defender XDR 고급 헌팅 템플릿 |
| `dtpl/templates/elastic_eql/*.eql` | Elastic EQL 템플릿 |
| `dtpl/templates/suricata/*.rules` | Suricata 규칙 템플릿 |
| `dtpl/templates/yara/*.yar` | YARA 규칙 템플릿 |
| `dtpl/examples/silverfox.json` | SilverFox 캠페인용 예시 변수 |
| `dtpl/render.py`, `dtpl/cli.py` | 렌더러, 검증기, CLI(`dtpl`) |
| `tests/test_render.py` | 22개 테스트: 렌더링, 매니페스트 검증, YAML/Suricata/YARA 출력, CLI |

## 빠른 시작

```bash
python -m dtpl list
python -m dtpl show sigma.win_service_nonbin
python -m dtpl validate
python -m dtpl render sigma.win_service_nonbin --vars dtpl/examples/silverfox.json
python -m dtpl render suricata.dns_query_domain --var rule_msg=test --var domain=evil.test --var sid=7
python -m dtpl render-all --vars dtpl/examples/silverfox.json --out out
```

## 변수

- 자리 표시자는 `{{name}}`(중괄호 안에 공백 허용).
- 템플릿이 선언하지 않은 변수는 무시되므로 하나의 공유 변수 파일을 모든 템플릿에 사용할 수 있습니다. `strict=True`면 알 수 없는 키가 오류가 됩니다.
- 필수 변수가 비어 있으면 변수 이름을 보여 주며 실패하고, 나머지는 기본값으로 채워집니다.
- `validate`는 모든 자리 표시자가 선언되었는지, 필수 변수가 사용되는지, 필수 변수에 기본값이 없는지, id가 고유한지, 파일이 존재하는지 확인합니다.

## 템플릿

| id | 종류 | 렌더링 결과 |
| --- | --- | --- |
| `sigma.win_service_nonbin` | sigma | 서비스 키 아래에서 `.jpg`/`.tmp`/…로 끝나는 레지스트리 `ImagePath` |
| `sigma.win_run_key_value` | sigma | 지정한 이름의 Run/RunOnce 값 |
| `sigma.win_defender_exclusion` | sigma | 이벤트 4657, ObjectName에 Defender 제외 키 포함 |
| `splunk.win_run_key` | splunk | 이미지 경로 조각이 있는 Run 키 레지스트리 변경 |
| `defender_xdr.driver_hash` | defender-xdr | 드라이버 SHA-256으로 `DeviceImageLoadEvents` 검색 |
| `elastic_eql.service_imagepath` | elastic-eql | 서비스 키 아래 레지스트리 수정 |
| `suricata.dns_query_domain` | suricata | 지정 도메인으로 끝나는 DNS 쿼리(`sid`/`rev` 포함) |
| `yara.sha256_match` | yara | `hash` 모듈로 SHA-256을 비교하는 PE 파일 |

## 범위

- 템플릿은 일반 로직과 자리 표시자만 포함하며, 예시 값은 SilverFox 캠페인의 공개 지표입니다(피해자 IP, 바이너리 없음).
- 동봉 템플릿의 YARA/Sigma 출력은 구문 검사만 수행됩니다. 운영 배포 전에 자체 환경에서 규칙을 조정하고 검증하세요.

## 테스트

```bash
pip install pyyaml yara-python
python -m unittest discover -s tests -v
```

## 라이선스

Apache-2.0 — [LICENSE](LICENSE) 참조.
