import requests
import json

cookies = {
    'focus-login-switch': 'saas',
    '__jdu': '17378179911882039024756',
    'shshshfpa': 'd30e05b9-1383-224e-35d5-30ba05be0a22-1739869409',
    'shshshfpx': 'd30e05b9-1383-224e-35d5-30ba05be0a22-1739869409',
    'shshshfpb': 'BApXW8HC4-vlA-Kup4cTM-occWc2-eLv4BnvHkyZB9xJ1NMtefJTTg5LHWCyaUOggKuMN7qfXhMNtIe014o1tvTc',
    'jdd69fo72b8lfeoe': 'YKPWHGVUMUHQE6TV36ICV3XAYAV2S3ZRX2AFG7AISR75RS5QA2AGOBS5GZOKDBTNGKHDKLZG5S5UHHLBWMYH6GOAFE',
    'mba_muid': '17378179911882039024756',
    'erp_erp': 'jining',
    'qid_uid': '81078697-7a8d-48e8-9b92-d3c77f416eff',
    'qid_fs': '1773760104551',
    'fp': '96a1015b087c696681ef881a28d7cbb6',
    'jd.erp.lang': 'zh_CN',
    'sgm_erp': 'jining',
    'focus-lang': 'zh_CN',
    'qid_erp': 'jining',
    'focus-client': 'WEB',
    'me_token': 'ee.QGK6VWgznndWT5GLIiMFAXHU6AQcaWB1oNL6nP8KhbGvZgp7L236SIfDm5lsPBHOUpnb3nX8-pDlJrdW.n2NSftOMxVYf09DsQQo_uA._UrUtkQ1uOY5BiDCXkH8RA',
    'logbook_u': 'jining',
    'focus-team-id': '00046419',
    '__jdv': '27922344|direct|-|none|-|1775995900766',
    'agile_user_name': 'jining',
    'ssa.jd-sep-web-shop': '59173b6c2e72c23e686dbdbf8889d06bf2cef8a97d037bdd8c03c316102c85ccf1c290caeb6d5490bf34ec7fbb56c357260036559fecac5fd3b3e562c1ae15e31b054bd7ce80332ee77353c58fb08980453c185f28edde478c791483b268e17603fc0bc716542bde19c4be532858f29baa18a5b104ed712bed8aa71aaa5fd379',
    'verify_uuid': '8400b426-2bbb-41f6-b8b3-1bbd3332d0b5',
    '3AB9D23F7A4B3CSS': 'jdd03AMSD3UEMOB44GWF7GK67C53MWDNHEUMDR7NEGDQCB7YGMTBSYEYODEK5RF7Q2VWPT5HU2V5Z5DIBVHYCGQQ7LQLYZEAAAAM5RMODGKYAAAAACUCAOB6BLDTM5MX',
    'wlfstk_smdl': 'wpxx8c2zehwcrgugqsqk5ezk8y0i2q5y',
    'TrackID': '1g01Ajs0KtUR5MB5l5fR3V7feyxbZIaxeo9ENSIvtIErDvACWIScjmWETO4klNOMZTlQhJvc3BuaUlsFA77EQNyri_lK4dKHrXz5HmDs_pjQ',
    'thor': '1BDEB3A2B79D06A84E1F95D93850A9D159C0835993D4A945F2AD2FECE4C94DECEE5CFDE5E60B9B9A752462D09CC4E70ABFB0FD79D46E424BBAE8717EF32B32BBAA862A5A02499D1DA442D328574137CDC0198F97C3472EE484EDEBCCCCF6165EE18D59FD6CF3E1F55D5A5C485E627B286D67D04C360ECE3365D10E7967369A23',
    'flash': '3__Cyos_2HjhTnM8h9M5lrNnpnWPmFdieqeiaSFOmm5NWI3c7qv2BOrDyMkvPAS8nUg86tcLPHSl6rUBD6l44qGYvSg4kck6vQykBGAARfHDGIoumcM5FvVwzDREfHt3Zu3dfH',
    'light_key': 'AASBKE7rOxgWQziEhC_QY6yal2RzTMQPY42b9zZeosaUCdlbi4suGW6Vy4xr1x93UyvHpCeY',
    'pinId': 'SBOQlgt0XzE',
    'pin': 'weareq',
    'unick': '%E7%A0%B4%E9%BC%93%E4%B8%87%E4%BA%BA%E6%8D%B6',
    'ceshi3.com': '201',
    '_tp': 'Z7djg3ZDLJ7I0JFxjZIZgQ%3D%3D',
    'logining': '1',
    '_pst': 'weareq',
    'sensorsdata2015session': '%7B%7D',
    'sensorsdata2015jssdkcross': '%7B%22distinct_id%22%3A%2215737%22%2C%22%24device_id%22%3A%22196aece028621ec-09fc6143f09924-1f525636-16a7f0-196aece02874630%22%2C%22props%22%3A%7B%7D%2C%22first_id%22%3A%22196aece028621ec-09fc6143f09924-1f525636-16a7f0-196aece02874630%22%7D',
    'userName': 'weareq',
    'userId': '16033940',
    'userIdType': '2',
    'uas_jtoken': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJjb21wYW55SWQiOiJqZGpyIiwidGlja2V0IjoiNmQxZWUwOTUzM2EyNjUxMTcyYzdkMGNlZTJkMDI2YWUiLCJhY2NvdW50VHlwZSI6MCwiaXNzIjoiVUFTIiwiZXhwIjozNTA0Mzk3MDQ0LCJ1c2VybmFtZSI6ImppbmluZyJ9.pOxtzj6qZYdx5Xu7jJ3dRktpRyMSHI-glv9zfe5MhH4',
    '_erp': 'jining',
    'erp': 'V6k5XKCPEPV3TSU95PNeyg==',
    'agile_golbal_theme': 'agile',
    '3AB9D23F7A4B3C9B': 'AMSD3UEMOB44GWF7GK67C53MWDNHEUMDR7NEGDQCB7YGMTBSYEYODEK5RF7Q2VWPT5HU2V5Z5DIBVHYCGQQ7LQLYZE',
    'ssa.origin-api': '2b16bf126a49e58d7aaf7d6b8a0030b3cdf9e47fa4b9f9b7ae062f521fd4d9de3305a78b272d1e2b9373d8c46c71c2f5dc2c75db92cdd2ea7b05a5162ad01dc595bc275e8be295cccb83a2c16ca671e21e5bdcb57b0072ee6fdbc2e0f57731d1aa9f10c8e2edbe98098af6db0f1ef36f718f5c781e58e905b2c586df734e942b',
    'ssa.origin-gateway': '66fd8fd459a60a025a1896a88dc48163520412af1c696eae17b9d008811f91920ec130b3d176a98080c4cdc578abd96e5a5419a1a85704b5a892a99b517738a8db55c8016f2351a00ceda789b3f94f0e648a0874c3b37db4cc329437160cdd5e816e121b8f5ef140258c1998560d6c81670351d636143c8e4646eb01e8dcb9b1',
    'token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6Imp6MG52ZkdaazZ1bGUycllFajFJIiwiZXhwIjoxNzc3Mjc3NDYxLCJpYXQiOjE3NzY2NzI2NjF9.gXkeFgAyhbLnPAjI-UExtdOeXX8lMH8u-Xzk0_YUwyU',
    'agile_golbal_workspace': '',
    'sso.jd.com': 'BJ.12E5A172207C3D8B1419F19B893F1062.2720260421092631',
    'ssa.global.ticket': '221ce142cd6b5b2f9e60b3c3ec2a2d0bd58c0072b49bbd4e6ef256fe5455c690',
    '_pan_': 'ED5B0A3F9BD7FA25BCE5468ED2720A15F5F904EAA8E1E7EA2E42F0C1DB47D9CDC62D3D63D0B3F077960D5D844A3F701C348230E8566B229015B030D20CFD741243B9C65026FED7F85BD07EE7E92D1473',
    'iam_token': 'eyJhbGciOiJIUzI1NiJ9.eyJ0bSI6IntcImV4cGlyZVwiOjE3NzY4MzkzOTAwOTksXCJjcmVhdGVkVGltZVwiOjE3NzY3NTI5OTAwOTksXCJoYXNPdHBcIjp0cnVlLFwiaWRcIjpcIktRNDZQTTBXNFZcIixcInNuXCI6XCJLUTQ2UE0wVzRWXCIsXCJlcnBcIjpcImppbmluZ1wiLFwic3RhdHVzXCI6XCJcIixcImNvZGVcIjpcIlwiLFwidkVycFwiOlwiamluaW5nXCIsXCJpcFwiOlwiXCIsXCJ1c2VyQWdlbnRcIjpcIlwiLFwib25saW5lU3RhdHVzXCI6XCJvbmxpbmVcIixcInNzb1Rva2VuRW5jcnlwdFwiOlwiXCIsXCJ0cnVzdGVkRGV2aWNlXCI6XCIxXCIsXCJicm93c2VyRnBcIjpcIllLUFdIR1ZVTVVIUUU2VFYzNklDVjNYQVlBVjJTM1pSWDJBRkc3QUlTUjc1UlM1UUEyQUdPQlM1R1pPS0RCVE5HS0hES0xaRzVTNVVISExCV01ZSDZHT0FGRVwiLFwicGluXCI6XCJ3ZWFyZXFcIn0iLCJleHAiOjE3NzY4MzkzOTB9.kDfiBm-4Q0dAPoJfBhZe4wMSo9EUt2FwKk74LKmvv2g',
    'clientId': '8fec6de467ad41b9830d1d771d334991',
    'qid_ls': '1776762963909',
    'qid_ts': '1776770231257',
    'qid_vis': '137',
    'qid_evord': '18760',
    'focus-token-type': '15',
    'X-JACP-TOKEN': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJtb2JpbGUiOiIxMzQ2NjU3MTE5MSIsInVzZXJJZCI6ImppbmluZyIsImVtYWlsIjoiamluaW5nQGpkLmNvbSIsInVzZXJuYW1lIjoiamluaW5nIiwiaWF0IjoxNzc2NzczODg0LCJpc3MiOiJ4aW5neXVuLmpkLmNvbSIsInN1YiI6InNzbyIsImV4cCI6MTc3Njg2MDI4NH0.ciHrfdlpZnSzKZ3EwH-ANfY8T42csHYRMjajiDvNc8yzIQhrSLJtj4ZyvyOSmcwhNNa9lIvMo70OWNF87TH7IzaKy6HxZ0pC8YosNReZoSR5jD8H8sHpeQGonc0GZNH5l2jYcvrFLnyGK1nQ9pNCw3_WDmSG9eEMJ_Y8BJmWYCym-dhvV7L39qBRoju_Qt7eErzF-QRnj6lYIx36_-8mtyD9zcU_LdJrWSEtjUVYPmXaL-DOCKMLIyw9n_UXg4kJ2I9OeHDN8rX4bfs-GAYroainNGOXH2z_PG7XJTrtLVYVw7M3HNP3gDFwQa1GOapune5KOJP9Cijua3aR-R_cxw',
    '__jda': '101385626.17378179911882039024756.1737817991.1775719118.1776773220.91',
    '__jdc': '101385626',
    'xingyun-lang': 'zh-CN',
    '__jdb': '101385626.26.17378179911882039024756|91.1776773220',
}

headers = {
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Content-Type': 'application/json;charset=UTF-8',
    'Origin': 'http://jagile.jd.com',
    'Pragma': 'no-cache',
    'Referer': 'http://jagile.jd.com/deeptest/quicktest/list?env=master',
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36',
    # 'Cookie': 'focus-login-switch=saas; __jdu=17378179911882039024756; shshshfpa=d30e05b9-1383-224e-35d5-30ba05be0a22-1739869409; shshshfpx=d30e05b9-1383-224e-35d5-30ba05be0a22-1739869409; shshshfpb=BApXW8HC4-vlA-Kup4cTM-occWc2-eLv4BnvHkyZB9xJ1NMtefJTTg5LHWCyaUOggKuMN7qfXhMNtIe014o1tvTc; jdd69fo72b8lfeoe=YKPWHGVUMUHQE6TV36ICV3XAYAV2S3ZRX2AFG7AISR75RS5QA2AGOBS5GZOKDBTNGKHDKLZG5S5UHHLBWMYH6GOAFE; mba_muid=17378179911882039024756; erp_erp=jining; qid_uid=81078697-7a8d-48e8-9b92-d3c77f416eff; qid_fs=1773760104551; fp=96a1015b087c696681ef881a28d7cbb6; jd.erp.lang=zh_CN; sgm_erp=jining; focus-lang=zh_CN; qid_erp=jining; focus-client=WEB; me_token=ee.QGK6VWgznndWT5GLIiMFAXHU6AQcaWB1oNL6nP8KhbGvZgp7L236SIfDm5lsPBHOUpnb3nX8-pDlJrdW.n2NSftOMxVYf09DsQQo_uA._UrUtkQ1uOY5BiDCXkH8RA; logbook_u=jining; focus-team-id=00046419; __jdv=27922344|direct|-|none|-|1775995900766; agile_user_name=jining; ssa.jd-sep-web-shop=59173b6c2e72c23e686dbdbf8889d06bf2cef8a97d037bdd8c03c316102c85ccf1c290caeb6d5490bf34ec7fbb56c357260036559fecac5fd3b3e562c1ae15e31b054bd7ce80332ee77353c58fb08980453c185f28edde478c791483b268e17603fc0bc716542bde19c4be532858f29baa18a5b104ed712bed8aa71aaa5fd379; verify_uuid=8400b426-2bbb-41f6-b8b3-1bbd3332d0b5; 3AB9D23F7A4B3CSS=jdd03AMSD3UEMOB44GWF7GK67C53MWDNHEUMDR7NEGDQCB7YGMTBSYEYODEK5RF7Q2VWPT5HU2V5Z5DIBVHYCGQQ7LQLYZEAAAAM5RMODGKYAAAAACUCAOB6BLDTM5MX; wlfstk_smdl=wpxx8c2zehwcrgugqsqk5ezk8y0i2q5y; TrackID=1g01Ajs0KtUR5MB5l5fR3V7feyxbZIaxeo9ENSIvtIErDvACWIScjmWETO4klNOMZTlQhJvc3BuaUlsFA77EQNyri_lK4dKHrXz5HmDs_pjQ; thor=1BDEB3A2B79D06A84E1F95D93850A9D159C0835993D4A945F2AD2FECE4C94DECEE5CFDE5E60B9B9A752462D09CC4E70ABFB0FD79D46E424BBAE8717EF32B32BBAA862A5A02499D1DA442D328574137CDC0198F97C3472EE484EDEBCCCCF6165EE18D59FD6CF3E1F55D5A5C485E627B286D67D04C360ECE3365D10E7967369A23; flash=3__Cyos_2HjhTnM8h9M5lrNnpnWPmFdieqeiaSFOmm5NWI3c7qv2BOrDyMkvPAS8nUg86tcLPHSl6rUBD6l44qGYvSg4kck6vQykBGAARfHDGIoumcM5FvVwzDREfHt3Zu3dfH; light_key=AASBKE7rOxgWQziEhC_QY6yal2RzTMQPY42b9zZeosaUCdlbi4suGW6Vy4xr1x93UyvHpCeY; pinId=SBOQlgt0XzE; pin=weareq; unick=%E7%A0%B4%E9%BC%93%E4%B8%87%E4%BA%BA%E6%8D%B6; ceshi3.com=201; _tp=Z7djg3ZDLJ7I0JFxjZIZgQ%3D%3D; logining=1; _pst=weareq; sensorsdata2015session=%7B%7D; sensorsdata2015jssdkcross=%7B%22distinct_id%22%3A%2215737%22%2C%22%24device_id%22%3A%22196aece028621ec-09fc6143f09924-1f525636-16a7f0-196aece02874630%22%2C%22props%22%3A%7B%7D%2C%22first_id%22%3A%22196aece028621ec-09fc6143f09924-1f525636-16a7f0-196aece02874630%22%7D; userName=weareq; userId=16033940; userIdType=2; uas_jtoken=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJjb21wYW55SWQiOiJqZGpyIiwidGlja2V0IjoiNmQxZWUwOTUzM2EyNjUxMTcyYzdkMGNlZTJkMDI2YWUiLCJhY2NvdW50VHlwZSI6MCwiaXNzIjoiVUFTIiwiZXhwIjozNTA0Mzk3MDQ0LCJ1c2VybmFtZSI6ImppbmluZyJ9.pOxtzj6qZYdx5Xu7jJ3dRktpRyMSHI-glv9zfe5MhH4; _erp=jining; erp=V6k5XKCPEPV3TSU95PNeyg==; agile_golbal_theme=agile; 3AB9D23F7A4B3C9B=AMSD3UEMOB44GWF7GK67C53MWDNHEUMDR7NEGDQCB7YGMTBSYEYODEK5RF7Q2VWPT5HU2V5Z5DIBVHYCGQQ7LQLYZE; ssa.origin-api=2b16bf126a49e58d7aaf7d6b8a0030b3cdf9e47fa4b9f9b7ae062f521fd4d9de3305a78b272d1e2b9373d8c46c71c2f5dc2c75db92cdd2ea7b05a5162ad01dc595bc275e8be295cccb83a2c16ca671e21e5bdcb57b0072ee6fdbc2e0f57731d1aa9f10c8e2edbe98098af6db0f1ef36f718f5c781e58e905b2c586df734e942b; ssa.origin-gateway=66fd8fd459a60a025a1896a88dc48163520412af1c696eae17b9d008811f91920ec130b3d176a98080c4cdc578abd96e5a5419a1a85704b5a892a99b517738a8db55c8016f2351a00ceda789b3f94f0e648a0874c3b37db4cc329437160cdd5e816e121b8f5ef140258c1998560d6c81670351d636143c8e4646eb01e8dcb9b1; token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6Imp6MG52ZkdaazZ1bGUycllFajFJIiwiZXhwIjoxNzc3Mjc3NDYxLCJpYXQiOjE3NzY2NzI2NjF9.gXkeFgAyhbLnPAjI-UExtdOeXX8lMH8u-Xzk0_YUwyU; agile_golbal_workspace=; sso.jd.com=BJ.12E5A172207C3D8B1419F19B893F1062.2720260421092631; ssa.global.ticket=221ce142cd6b5b2f9e60b3c3ec2a2d0bd58c0072b49bbd4e6ef256fe5455c690; _pan_=ED5B0A3F9BD7FA25BCE5468ED2720A15F5F904EAA8E1E7EA2E42F0C1DB47D9CDC62D3D63D0B3F077960D5D844A3F701C348230E8566B229015B030D20CFD741243B9C65026FED7F85BD07EE7E92D1473; iam_token=eyJhbGciOiJIUzI1NiJ9.eyJ0bSI6IntcImV4cGlyZVwiOjE3NzY4MzkzOTAwOTksXCJjcmVhdGVkVGltZVwiOjE3NzY3NTI5OTAwOTksXCJoYXNPdHBcIjp0cnVlLFwiaWRcIjpcIktRNDZQTTBXNFZcIixcInNuXCI6XCJLUTQ2UE0wVzRWXCIsXCJlcnBcIjpcImppbmluZ1wiLFwic3RhdHVzXCI6XCJcIixcImNvZGVcIjpcIlwiLFwidkVycFwiOlwiamluaW5nXCIsXCJpcFwiOlwiXCIsXCJ1c2VyQWdlbnRcIjpcIlwiLFwib25saW5lU3RhdHVzXCI6XCJvbmxpbmVcIixcInNzb1Rva2VuRW5jcnlwdFwiOlwiXCIsXCJ0cnVzdGVkRGV2aWNlXCI6XCIxXCIsXCJicm93c2VyRnBcIjpcIllLUFdIR1ZVTVVIUUU2VFYzNklDVjNYQVlBVjJTM1pSWDJBRkc3QUlTUjc1UlM1UUEyQUdPQlM1R1pPS0RCVE5HS0hES0xaRzVTNVVISExCV01ZSDZHT0FGRVwiLFwicGluXCI6XCJ3ZWFyZXFcIn0iLCJleHAiOjE3NzY4MzkzOTB9.kDfiBm-4Q0dAPoJfBhZe4wMSo9EUt2FwKk74LKmvv2g; clientId=8fec6de467ad41b9830d1d771d334991; qid_ls=1776762963909; qid_ts=1776770231257; qid_vis=137; qid_evord=18760; focus-token-type=15; X-JACP-TOKEN=eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJtb2JpbGUiOiIxMzQ2NjU3MTE5MSIsInVzZXJJZCI6ImppbmluZyIsImVtYWlsIjoiamluaW5nQGpkLmNvbSIsInVzZXJuYW1lIjoiamluaW5nIiwiaWF0IjoxNzc2NzczODg0LCJpc3MiOiJ4aW5neXVuLmpkLmNvbSIsInN1YiI6InNzbyIsImV4cCI6MTc3Njg2MDI4NH0.ciHrfdlpZnSzKZ3EwH-ANfY8T42csHYRMjajiDvNc8yzIQhrSLJtj4ZyvyOSmcwhNNa9lIvMo70OWNF87TH7IzaKy6HxZ0pC8YosNReZoSR5jD8H8sHpeQGonc0GZNH5l2jYcvrFLnyGK1nQ9pNCw3_WDmSG9eEMJ_Y8BJmWYCym-dhvV7L39qBRoju_Qt7eErzF-QRnj6lYIx36_-8mtyD9zcU_LdJrWSEtjUVYPmXaL-DOCKMLIyw9n_UXg4kJ2I9OeHDN8rX4bfs-GAYroainNGOXH2z_PG7XJTrtLVYVw7M3HNP3gDFwQa1GOapune5KOJP9Cijua3aR-R_cxw; __jda=101385626.17378179911882039024756.1737817991.1775719118.1776773220.91; __jdc=101385626; xingyun-lang=zh-CN; __jdb=101385626.26.17378179911882039024756|91.1776773220',
}


def build_json_param(req):
    """
    传入 req 字典，自动生成完整的 jsonParam 字符串
    :param req: 字典格式，例如 {"botId":"671", "cidList":[...], ...}
    :return: 符合要求的完整结构字符串（可直接存入数据库/传给接口）
    """
    # 固定部分
    part1 = {"userPin": "webchattest_1024"}

    part2 = {
        "module": "outboundcrm",
        "params": {
            "appPin": "renho",
            "userPin": "renho",
            "keyword": "电话",
            "botId": 108227,
            "cid": 608687,
            "currentPage": 1,
            "pageSize": 20,
            "mode": {
                "type": "question",
                "scope": ["ir"]
            },
            "req": req,  # 你传入的 req 放这里
        },
        "sysName": "management",
        "uri": "llmSearchReplace/v1/llm/search"
    }

    # 组合成最终列表
    data = [part1, part2]

    # 压缩成一行字符串（你要的格式）
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))



def execute(param: str) -> str:
    req = build_json_param(param)
    # print(f"req:{req}")
    json_data = {
        'belongId': 344,
        'divId': 75050,
        'id': 440545,
        'interfaceName': 'com.jd.jimi3.open.IOpenModuleService',
        'interfaceType': 'JSF',
        'lineId': 344,
        'name': '创建智能巡检任务',
        'parentId': 75050,
        'sign': 1,
        'status': 0,
        'type': 'InterfacePage',
        'key': '440545',
        'alias': 'OPEN.EXT.UAT:outboundcrm',
        'callType': 0,
        'clientType': 'generic',
        'compareRuleInfo': {
            'presets': [],
            'compareScript': [],
        },
        'compareRuleInfoStr': '{"compareScript":[],"ignoreNull":0,"ignoreOrder":0,"ignorePaths":"","presets":[]}',
        'createTime': 1763628046000,
        'creator': 'jining',
        'eoneEnv': '',
        'inputParamType': 'com.jd.web.gw.entity.SessionInfo,com.jd.web.gw.entity.RequestInfo',
        'interfaceId': 201546,
        'ipPort': '',
        'isForceBot': 0,
        # 'jsonParam': '[\n    {\n        "userPin": "webchattest_1024"\n    },\n    {\n        "module": "outboundcrm",\n        "params": {\n            "appPin": "renho",\n            "userPin": "renho",\n            "keyword": "电话",\n            "botId": 108227,\n            "cid": 608687,\n            "currentPage": 1,\n            "pageSize": 20,\n            "mode": {\n                "type": "question",\n                "scope": [\n                    "ir"\n                ]\n            },\n            "req": {\n                "botId": "671",\n                "cidList": [\n                    "10997",\n                    "10094",\n                    "10093",\n                    "10088",\n                    "10086"\n                ],\n                "keyword": "你",\n                "llmSearchReplaceConditionList": [\n                    {\n                        "llmSearchType": "prompt",\n                        "llmSearchSubTypeList": [\n                            "chatPrompt",\n                            "intentPrompt",\n                            "markPrompt"\n                        ]\n                    }\n                ]\n            }\n        },\n        "sysName": "management",\n        "uri": "llmSearchReplace/v1/llm/search"\n    }\n]',
        # "jsonParam": '[{"userPin":"webchattest_1024"},{"module":"outboundcrm","params":{"appPin":"renho","userPin":"renho","keyword":"电话","botId":108227,"cid":608687,"currentPage":1,"pageSize":20,"mode":{"type":"question","scope":["ir"]},'
        #              '"req":{"botId":"671","cidList":["10997","10094","10093","10088","10086"],'
        #              '"keyword":"你","llmSearchReplaceConditionList":[{"llmSearchType":"prompt","llmSearchSubTypeList":["chatPrompt","intentPrompt","markPrompt"]}]}},'
        #              '"sysName":"management","uri":"llmSearchReplace/v1/llm/search"}]',

        "jsonParam": '[{"userPin":"webchattest_1024"},{"module":"outboundcrm","params":{"appPin":"renho","userPin":"renho","keyword":"电话","botId":108227,"cid":608687,"currentPage":1,"pageSize":20,"mode":{"type":"question","scope":["ir"]},'
                     '"req":{"pageSize":20, "botId":"671",'
                     '"cidList":["699888","699824","699817","699812","699785","699644","699637","699631","699629","699628","699619","699618","699602","699590","699544","699533","699527","699526","699525","699520","699517","699511","699505","699504","699503","699485","699434","699388","699382","699381","699375","699367","699352","699351","699342","699324","699323","699318","699297","699280","699253","699239","699214","699203","699199","699151","699150","699149","699132","699129","699126","699119","699099","699098","699092","699089","699087","699082","699052","698973","698965","698870","698869","698864","698862","698682","698677","698676","698663","698565","698559","698552","698551","698464","698350","698343","698328","698327","698304","698227","698196","698190","698184","698102","698101","698098","698081","698078","698077","671423","671373","671339","671337","671283","671282","671266","671260","671259","671258","671257","671256","671248","671242","671241","671240","671230","671223","671219","671140","671116","671101","671100","671094","671081","671080","671060","671033","671026","671025","671022","671004","670989","670977","670971","670952","670946","670942","670936","670851","670821","670778","670777","670766","670765","670764","670763","670757","670729","670727","670726","670717","670700","670679","670674","670670","670665","670631","670622","670608","670603","670602","670601","670600","670590","670508","670507","670506","670481","670480","670479","670418","670417","670405","670400","670397","670378","670377","670359","670320","670314","670242","670145","670133","670132","670131","670130","670128","670127","669618","669617","669462","669461","669380","669364","668920","668891","668886","668865","668860","668776","668761","668760","668759","668672","668629","668370","668239","668230","668229","643297","643020","642980","642904","642903","642779","642775","642770","642755","642754","642743","642741","642722","642664","642663","642607","642600"],'
                     '"keyword":"1","llmSearchReplaceConditionList":[{"llmSearchType":"rag","llmSearchSubTypeList":["ragName","ragDesc","ragContent"]}]}},'
                     '"sysName":"management","uri":"llmSearchReplace/v1/llm/search"}]',
        # 'jsonParam': req,
        'matchType': '0',
        'method': 'process',
        'modelName': '创建智能巡检任务',
        'serialization': 'msgpack',
        'serializerFeature': 'JSON',
        'siteType': 0,
        'token': 'openextuat@open-isobk',
        'traced': False,
        'active': True,
        'overtime': '',
        'mockType': 0,
    }
    response = requests.post(
        'http://intest-manager.jd.com/api/v1/invokeJsfByCallType',
        cookies=cookies,
        headers=headers,
        json=json_data,
        verify=False,
    )
    return response.text



# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"belongId":344,"divId":75050,"id":440545,"interfaceName":"com.jd.jimi3.open.IOpenModuleService","interfaceType":"JSF","lineId":344,"name":"创建智能巡检任务","parentId":75050,"sign":1,"status":0,"type":"InterfacePage","key":"440545","alias":"OPEN.EXT.UAT:outboundcrm","callType":0,"clientType":"generic","compareRuleInfo":{"presets":[],"compareScript":[]},"compareRuleInfoStr":"{\\"compareScript\\":[],\\"ignoreNull\\":0,\\"ignoreOrder\\":0,\\"ignorePaths\\":\\"\\",\\"presets\\":[]}","createTime":1763628046000,"creator":"jining","eoneEnv":"","inputParamType":"com.jd.web.gw.entity.SessionInfo,com.jd.web.gw.entity.RequestInfo","interfaceId":201546,"ipPort":"","isForceBot":0,"jsonParam":"[\\n    {\\n        \\"userPin\\": \\"webchattest_1024\\"\\n    },\\n    {\\n        \\"module\\": \\"outboundcrm\\",\\n        \\"params\\": {\\n            \\"appPin\\": \\"renho\\",\\n            \\"userPin\\": \\"renho\\",\\n            \\"keyword\\": \\"电话\\",\\n            \\"botId\\": 108227,\\n            \\"cid\\": 608687,\\n            \\"currentPage\\": 1,\\n            \\"pageSize\\": 20,\\n            \\"mode\\": {\\n                \\"type\\": \\"question\\",\\n                \\"scope\\": [\\n                    \\"ir\\"\\n                ]\\n            },\\n            \\"req\\": {\\n                \\"botId\\": \\"671\\",\\n                \\"cidList\\": [\\n                    \\"10997\\",\\n                    \\"10094\\",\\n                    \\"10093\\",\\n                    \\"10088\\",\\n                    \\"10086\\"\\n                ],\\n                \\"keyword\\": \\"你\\",\\n                \\"llmSearchReplaceConditionList\\": [\\n                    {\\n                        \\"llmSearchType\\": \\"prompt\\",\\n                        \\"llmSearchSubTypeList\\": [\\n                            \\"chatPrompt\\",\\n                            \\"intentPrompt\\",\\n                            \\"markPrompt\\"\\n                        ]\\n                    }\\n                ]\\n            }\\n        },\\n        \\"sysName\\": \\"management\\",\\n        \\"uri\\": \\"llmSearchReplace/v1/llm/search\\"\\n    }\\n]","matchType":"0","method":"process","modelName":"创建智能巡检任务","serialization":"msgpack","serializerFeature":"JSON","siteType":0,"token":"openextuat@open-isobk","traced":false,"active":true,"overtime":"","mockType":0}'.encode()
#response = requests.post(
#    'http://intest-manager.jd.com/api/v1/invokeJsfByCallType',
#    cookies=cookies,
#    headers=headers,
#    data=data,
#    verify=False,
#)

if __name__ == '__main__':
    data = '{"pageSize":20,"scrollId":"AE73966A246B47F08AB4706670D9E9B3","botId":671,"cidList":["699888","699824","699817","699812","699785","699644","699637","699631","699629","699628","699619","699618","699602","699590","699544","699533","699527","699526","699525","699520","699517","699511","699505","699504","699503","699485","699434","699388","699382","699381","699375","699367","699352","699351","699342","699324","699323","699318","699297","699280","699253","699239","699214","699203","699199","699151","699150","699149","699132","699129","699126","699119","699099","699098","699092","699089","699087","699082","699052","698973","698965","698870","698869","698864","698862","698682","698677","698676","698663","698565","698559","698552","698551","698464","698350","698343","698328","698327","698304","698227","698196","698190","698184","698102","698101","698098","698081","698078","698077","671423","671373","671339","671337","671283","671282","671266","671260","671259","671258","671257","671256","671248","671242","671241","671240","671230","671223","671219","671140","671116","671101","671100","671094","671081","671080","671060","671033","671026","671025","671022","671004","670989","670977","670971","670952","670946","670942","670936","670851","670821","670778","670777","670766","670765","670764","670763","670757","670729","670727","670726","670717","670700","670679","670674","670670","670665","670631","670622","670608","670603","670602","670601","670600","670590","670508","670507","670506","670481","670480","670479","670418","670417","670405","670400","670397","670378","670377","670359","670320","670314","670242","670145","670133","670132","670131","670130","670128","670127","669618","669617","669462","669461","669380","669364","668920","668891","668886","668865","668860","668776","668761","668760","668759","668672","668629","668370","668239","668230","668229","643297","643020","642980","642904","642903","642779","642775","642770","642755","642754","642743","642741","642722","642664","642663","642607","642600"],"keyword":"1","llmSearchReplaceConditionList":[{"llmSearchType":"rag","llmSearchSubTypeList":["ragName","ragDesc","ragContent"]}]}'
    res = execute(data)
    print(f"结果:{res}")