import spacy
import pykakasi

# 日本語をローマ字に変換する関数
def japanese_to_romaji(text):
    kakasi = pykakasi.kakasi()
    kakasi.setMode('H', 'a')  # ひらがなをローマ字に
    kakasi.setMode('K', 'a')  # カタカナをローマ字に
    kakasi.setMode('J', 'a')  # 漢字をローマ字に
    conv = kakasi.getConverter()
    return conv.do(text)

class NaturalLanguageToLogic:
    def __init__(self):
        self.documents = []
        self.nlp = spacy.load('ja_ginza_electra') 
        self.translated_expressions = []

    def add(self, document):
        self.documents.append(document)
        self._translate_document(document)

    def _translate_document(self, document):
        parsed_doc = self.nlp(document)
        result = self._generate_logical_expressions(parsed_doc)
        self.translated_expressions.append(result)

    def __iadd__(self, other):
        self.add(other)
        return self

    def __iter__(self):
        return iter(self.translated_expressions)
    
    def writeLLP(self, filename):
        with open(filename, 'w', encoding='utf-8') as file:
            for idx, expression in enumerate(self.translated_expressions, 1):
                file.write(f"{idx}: '{expression}',\n")

    def _get_lower_modifiers(self, token):
        if not list(token.children):
            return japanese_to_romaji(token.lemma_)

        for child in sorted(token.children, key=lambda c: c.i):
            if child.dep_ in ('nsubj', 'obj', 'obl','amod', 'acl', 'nmod', 'advmod', 'compound'):
                return self._get_lower_modifiers(child)
            elif child.dep_ == 'prep' and child.nbor(1).dep_ == 'pobj':
                return self._get_lower_modifiers(child.nbor(1))

        return japanese_to_romaji(token.lemma_)

    def _get_all_modifiers(self, token):
        modifiers = [token.lemma_]

        for child in sorted(token.children, key=lambda c: c.i):
            if child.dep_ in ('nsubj', 'obj', 'obl', 'amod', 'acl', 'nmod', 'advmod', 'compound'):
                modifiers.extend(self._get_all_modifiers(child))
            elif child.dep_ == 'prep' and child.nbor(1).dep_ == 'pobj':
                modifiers.extend(self._get_all_modifiers(child.nbor(1)))

        return modifiers

    def _check_for_left_or_right(self, token):
        modifiers = self._get_all_modifiers(token)

        if '右' in modifiers:
            return 1
        elif '左' in modifiers:
            return -1
        else:
            return 0

    def _replace_specific_token(self, modifier):
        if modifier == 'saisho':
            return '1'
        elif modifier == 'mannaka':
            return '3' 
        else:
            return modifier

    def _check_for_neighbor(self, token):
        modifiers = self._get_all_modifiers(token)

        if '隣' in modifiers or '隣家' in modifiers:
            return 1
        else:
            return 0

    def _check_for_negation(self, token):
        if token.lemma_ == 'ない':
            return 1
        for child in token.children:
            if self._check_for_negation(child) == 1:
                return 1
        return 0

    def _generate_logical_expressions(self, doc):
        expressions = []
        for token in doc:
            if token.dep_ == 'ROOT' and token.pos_ == 'VERB':
                arguments = []
                for child in sorted(token.children, key=lambda c: c.i):
                    if child.dep_ in ('nsubj', 'obj', 'obl', 'dislocated'):
                        noun_phrase = self._get_lower_modifiers(child)
                        modified_noun_phrase = self._replace_specific_token(noun_phrase)
                        arguments.append(modified_noun_phrase)

                if len(arguments) == 2:
                    check_result_lr = self._check_for_left_or_right(token)
                    check_result_neighbor = self._check_for_neighbor(token)
                    negation_check = self._check_for_negation(token)

                    if check_result_neighbor == 1:
                        logical_expression = f"({arguments[0]} == ({arguments[1]} + 1)) | ({arguments[0]} == ({arguments[1]} - 1))"
                    elif check_result_lr == 1:
                        logical_expression = f"{arguments[0]} == ({arguments[1]} + 1)"
                    elif negation_check == 1:
                        logical_expression = f"{arguments[0]} != {arguments[1]}"
                    else:
                        logical_expression = f"{arguments[0]} == {arguments[1]}"

                    expressions.append(logical_expression)

            elif token.dep_ == 'ROOT' and token.pos_ == 'NOUN':
                arguments = [self._get_lower_modifiers(child) for child in token.children if child.dep_ in ('nsubj', 'obj', 'obl', 'acl', 'nmod')]
                arguments = [japanese_to_romaji(arg) for arg in arguments]

                if len(arguments) >= 2:
                    negation_check = self._check_for_negation(token)
                    if negation_check == 1:
                        logical_expression = f"{arguments[0]} != {arguments[1]}"
                    else:
                        logical_expression = f"{arguments[0]} == {arguments[1]}"

                    expressions.append(logical_expression)

        return expressions
