from django.test import TestCase

# Create your tests here.

from app01.utils import get_es_client


# class ElasticSearchConnectionTest(TestCase):
#     def test_es_connection(self):
#         # 调用函数，获取客户端实例
#         es = get_es_client()
#
#         # 测试集群信息
#         info = es.info()
#         print("✅ ES 集群名称:", info.get('cluster_name'))
#         print("✅ ES 版本:", info.get('version', {}).get('number'))
#
#         # 测试搜索（允许无结果，只验证不报错）
#         res = es.search(index="*", body={"query": {"match_all": {}}}, size=1)
#         print("✅ 搜索命中数:", res['hits']['total']['value'])
#
#         # 断言：至少能连上
#         self.assertIn('cluster_name', info)






