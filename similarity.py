#!/usr/bin/env python3
import ast
import tokenize
import io
import os
import argparse
import math
from collections import defaultdict, Counter
from pathlib import Path


class CodePreprocessor:
    def __init__(self):
        pass

    def tokenize_with_normalization(self, code):
        tokens = []
        local_mapping = {}
        counter = 0

        def normalize_name(name):
            nonlocal counter
            if name not in local_mapping:
                counter += 1
                local_mapping[name] = f"VAR_{counter}"
            return local_mapping[name]

        try:
            tokens_obj = tokenize.generate_tokens(io.StringIO(code).readline)
            for tok in tokens_obj:
                tok_type, tok_string, _, _, _ = tok
                if tok_type == tokenize.COMMENT:
                    continue
                elif tok_type == tokenize.NAME:
                    normalized = normalize_name(tok_string)
                    tokens.append(('NAME', normalized))
                elif tok_type not in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.NL):
                    tokens.append((tokenize.tok_name[tok_type], tok_string))
        except:
            pass
        return tokens

    def normalize_code(self, code):
        local_mapping = {}
        counter = 0

        def normalize_name(name):
            nonlocal counter
            if name not in local_mapping:
                counter += 1
                local_mapping[name] = f"VAR_{counter}"
            return local_mapping[name]

        tree = ast.parse(code)
        normalizer = NameNormalizer(normalize_name)
        normalizer.visit(tree)
        return ast.unparse(tree)


class NameNormalizer(ast.NodeTransformer):
    def __init__(self, normalize_func):
        self.normalize = normalize_func

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Load, ast.Del)):
            node.id = self.normalize(node.id)
        return node

    def visit_FunctionDef(self, node):
        node.name = self.normalize(node.name)
        self.generic_visit(node)
        return node

    def visit_ClassDef(self, node):
        node.name = self.normalize(node.name)
        self.generic_visit(node)
        return node

    def visit_AsyncFunctionDef(self, node):
        node.name = self.normalize(node.name)
        self.generic_visit(node)
        return node

    def visit_arg(self, node):
        node.arg = self.normalize(node.arg)
        return node


class ASTFeatureExtractor:
    def extract_structure(self, code):
        try:
            tree = ast.parse(code)
            return self._walk_ast(tree)
        except:
            return []

    def _walk_ast(self, node):
        structure = []
        for child in ast.walk(node):
            node_type = type(child).__name__
            if node_type in ('FunctionDef', 'ClassDef', 'AsyncFunctionDef',
                           'If', 'For', 'While', 'Try', 'With',
                           'Return', 'Break', 'Continue', 'Raise',
                           'Call', 'BinOp', 'UnaryOp', 'Compare'):
                structure.append(node_type)
        return structure


class NGramExtractor:
    def __init__(self, n=3):
        self.n = n

    def extract(self, sequence):
        ngrams = []
        for i in range(len(sequence) - self.n + 1):
            ngram = tuple(sequence[i:i + self.n])
            ngrams.append(ngram)
        return ngrams


class SimilarityCalculator:
    @staticmethod
    def cosine_similarity(vec1, vec2):
        all_keys = set(vec1.keys()) | set(vec2.keys())
        dot_product = sum(vec1.get(k, 0) * vec2.get(k, 0) for k in all_keys)
        normA = math.sqrt(sum(v * v for v in vec1.values()))
        normB = math.sqrt(sum(v * v for v in vec2.values()))
        if normA == 0 or normB == 0:
            return 0.0
        return dot_product / (normA * normB)

    @staticmethod
    def jaccard_similarity(set1, set2):
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        if union == 0:
            return 0.0
        return intersection / union

    @staticmethod
    def weighted_similarity(cosine, jaccard, cosine_weight=0.5):
        return cosine * cosine_weight + jaccard * (1 - cosine_weight)


class SingleLinkClustering:
    def __init__(self, threshold=0.7):
        self.threshold = threshold

    def cluster(self, files, similarity_matrix):
        n = len(files)
        if n == 0:
            return []

        dist_matrix = [[1.0 - similarity_matrix[i][j] for j in range(n)] for i in range(n)]

        clusters = [[i] for i in range(n)]
        active = [True] * n

        while True:
            min_dist = float('inf')
            merge_i = merge_j = -1

            for i in range(n):
                if not active[i]:
                    continue
                for j in range(i + 1, n):
                    if not active[j]:
                        continue
                    if dist_matrix[i][j] < min_dist:
                        min_dist = dist_matrix[i][j]
                        merge_i = i
                        merge_j = j

            if min_dist > (1.0 - self.threshold) or merge_i == -1:
                break

            new_cluster_idx = min(merge_i, merge_j)
            old_cluster_idx = max(merge_i, merge_j)

            clusters[new_cluster_idx].extend(clusters[old_cluster_idx])
            clusters[old_cluster_idx] = []
            active[old_cluster_idx] = False

            for k in range(n):
                if k == new_cluster_idx or k == old_cluster_idx or not active[k]:
                    continue
                new_dist = min(dist_matrix[new_cluster_idx][k], dist_matrix[old_cluster_idx][k])
                dist_matrix[new_cluster_idx][k] = new_dist
                dist_matrix[k][new_cluster_idx] = new_dist

        result = []
        for i in range(n):
            if active[i]:
                file_cluster = [files[idx] for idx in clusters[i]]
                result.append(file_cluster)

        return result


class PlagiarismDetector:
    def __init__(self, src_dir, threshold=0.7):
        self.src_dir = Path(src_dir)
        self.threshold = threshold
        self.preprocessor = CodePreprocessor()
        self.ast_extractor = ASTFeatureExtractor()
        self.ngram_extractor = NGramExtractor(n=3)
        self.files = []
        self.features = {}

    def collect_files(self):
        self.files = sorted(self.src_dir.rglob("*.py"))
        return self.files

    def extract_features(self, file_path):
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            code = f.read()

        tokens = self.preprocessor.tokenize_with_normalization(code)
        token_strings = [t[1] for t in tokens]

        ast_structure = self.ast_extractor.extract_structure(code)

        token_ngrams = self.ngram_extractor.extract(token_strings)
        ast_ngrams = self.ngram_extractor.extract(ast_structure)

        combined_ngrams = token_ngrams + ast_ngrams

        return {
            'token_vector': Counter(token_strings),
            'ngram_set': set(combined_ngrams),
            'tokens': token_strings,
            'ast_structure': ast_structure
        }

    def process_all_files(self):
        self.collect_files()
        for file_path in self.files:
            self.features[str(file_path)] = self.extract_features(file_path)
        return self.features

    def compute_similarity_matrix(self):
        n = len(self.files)
        matrix = [[0.0] * n for _ in range(n)]

        for i in range(n):
            for j in range(i, n):
                if i == j:
                    matrix[i][j] = 1.0
                else:
                    f1, f2 = str(self.files[i]), str(self.files[j])
                    feat1, feat2 = self.features[f1], self.features[f2]

                    cosine = SimilarityCalculator.cosine_similarity(
                        feat1['token_vector'], feat2['token_vector']
                    )
                    jaccard = SimilarityCalculator.jaccard_similarity(
                        feat1['ngram_set'], feat2['ngram_set']
                    )
                    similarity = SimilarityCalculator.weighted_similarity(cosine, jaccard, cosine_weight=0.6)
                    matrix[i][j] = matrix[j][i] = similarity

        return matrix

    def generate_report(self, similarity_matrix, cluster=False):
        report = []
        report.append("=" * 80)
        report.append("代码相似度检测报告")
        report.append(f"源目录: {self.src_dir}")
        report.append(f"相似度阈值: {self.threshold * 100:.0f}%")
        report.append("=" * 80)
        report.append("")

        report.append("文件列表:")
        for idx, file_path in enumerate(self.files):
            report.append(f"  [{idx}] {file_path.relative_to(self.src_dir)}")
        report.append("")

        report.append("相似度矩阵:")
        header = " " * 8
        for i in range(len(self.files)):
            header += f"{i:6d} "
        report.append(header)
        for i in range(len(self.files)):
            row = f"[{i:4d}]  "
            for j in range(len(self.files)):
                sim = similarity_matrix[i][j] * 100
                row += f"{sim:5.1f}% "
            report.append(row)
        report.append("")

        report.append("可疑文件对 (相似度 >= {:.0f}%):".format(self.threshold * 100))
        suspicious_pairs = []
        for i in range(len(self.files)):
            for j in range(i + 1, len(self.files)):
                if similarity_matrix[i][j] >= self.threshold:
                    suspicious_pairs.append((i, j, similarity_matrix[i][j]))

        if suspicious_pairs:
            for i, j, sim in sorted(suspicious_pairs, key=lambda x: -x[2]):
                f1 = self.files[i].relative_to(self.src_dir)
                f2 = self.files[j].relative_to(self.src_dir)
                report.append(f"  {sim * 100:5.1f}% - {f1}  <->  {f2}")
        else:
            report.append("  未发现可疑文件对")
        report.append("")

        if cluster:
            report.append("文件聚类结果:")
            clustering = SingleLinkClustering(threshold=self.threshold)
            clusters = clustering.cluster(self.files, similarity_matrix)
            for idx, cluster_files in enumerate(clusters, 1):
                if len(cluster_files) > 1:
                    report.append(f"  聚类 {idx} ({len(cluster_files)} 个文件):")
                    for f in cluster_files:
                        report.append(f"    - {f.relative_to(self.src_dir)}")
                else:
                    report.append(f"  聚类 {idx} (独立文件):")
                    report.append(f"    - {cluster_files[0].relative_to(self.src_dir)}")
            report.append("")

        return "\n".join(report)


def main():
    parser = argparse.ArgumentParser(description='Python代码相似度检测工具')
    parser.add_argument('--src', required=True, help='源代码目录路径')
    parser.add_argument('--threshold', type=float, default=0.7, help='相似度阈值 (默认: 0.7)')
    parser.add_argument('--cluster', action='store_true', help='启用聚类功能')
    args = parser.parse_args()

    detector = PlagiarismDetector(src_dir=args.src, threshold=args.threshold)

    print("正在处理文件...")
    detector.process_all_files()

    print(f"共处理 {len(detector.files)} 个文件")
    print()

    similarity_matrix = detector.compute_similarity_matrix()
    report = detector.generate_report(similarity_matrix, cluster=args.cluster)
    print(report)


if __name__ == '__main__':
    main()
