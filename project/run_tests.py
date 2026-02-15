#!/usr/bin/env python
"""
Basketball Analysis System - Complete Test Runner
Executa todos os testes do sistema e gera relatório
"""
import os
import sys
import django
import unittest
from typing import List, Tuple, Type

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

# Importar testes
from tests import (
    GameModelTest,
    EventModelTest,
    ScoreboardParserTest,
    EventDetectorTest,
    DelayDetectorTest,
    APITest
)

class TestRunner:
    """Executa e reporta testes"""
    
    def __init__(self):
        self.passed: int = 0
        self.failed: int = 0
        self.errors: List[Tuple[unittest.TestCase, str]] = []
        self.results: List[unittest.TestResult] = []
    
    def run_model_tests(self):
        """Executa testes de modelos"""
        print("\\n" + "="*70)
        print("🧪 TESTES DE MODELOS")
        print("="*70)
        
        test_classes: List[Type[unittest.TestCase]] = [GameModelTest, EventModelTest]
        
        for test_class in test_classes:
            print(f"\n📋 {test_class.__name__}")
            suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
            runner = unittest.TextTestRunner(verbosity=2)
            result = runner.run(suite)
            
            self.passed += result.testsRun - len(result.failures) - len(result.errors)
            self.failed += len(result.failures) + len(result.errors)
            
            if result.failures:
                self.errors.extend(result.failures)
            if result.errors:
                self.errors.extend(result.errors)
    
    def run_vision_tests(self):
        """Executa testes de visão"""
        print("\\n" + "="*70)
        print("👁️  TESTES DE VISÃO (OCR/Scoreboard)")
        print("="*70)
        
        test_classes: List[Type[unittest.TestCase]] = [ScoreboardParserTest]
        
        for test_class in test_classes:
            print(f"\\n📋 {test_class.__name__}")
            suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
            runner = unittest.TextTestRunner(verbosity=2)
            result: unittest.TestResult = runner.run(suite)
            
            self.passed += result.testsRun - len(result.failures) - len(result.errors)
            self.failed += len(result.failures) + len(result.errors)
            
            if result.failures:
                self.errors.extend(result.failures)
            if result.errors:
                self.errors.extend(result.errors)
    
    def run_detection_tests(self):
        """Executa testes de detecção"""
        print("\n" + "="*70)
        print("🎯 TESTES DE DETECÇÃO")
        print("="*70)
        
        test_classes: List[Type[unittest.TestCase]] = [EventDetectorTest, DelayDetectorTest]
        
        for test_class in test_classes:
            print(f"\n📋 {test_class.__name__}")
            suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
            runner = unittest.TextTestRunner(verbosity=2)
            result: unittest.TestResult = runner.run(suite)
            
            self.passed += result.testsRun - len(result.failures) - len(result.errors)
            self.failed += len(result.failures) + len(result.errors)
            
            if result.failures:
                self.errors.extend(result.failures)
            if result.errors:
                self.errors.extend(result.errors)
    
    def run_api_tests(self):
        """Executa testes de API"""
        print("\n" + "="*70)
        print("🌐 TESTES DE API REST")
        print("="*70)
        
        test_classes: List[Type[unittest.TestCase]] = [APITest]
        
        for test_class in test_classes:
            print(f"\n📋 {test_class.__name__}")
            suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
            runner = unittest.TextTestRunner(verbosity=2)
            result: unittest.TestResult = runner.run(suite)
            
            self.passed += result.testsRun - len(result.failures) - len(result.errors)
            self.failed += len(result.failures) + len(result.errors)
            
            if result.failures:
                self.errors.extend(result.failures)
            if result.errors:
                self.errors.extend(result.errors)
    
    def print_summary(self) -> None:
        """Exibe resumo dos testes"""
        print("\n" + "=" * 70)
        print("📊 RESUMO DOS TESTES")
        print("=" * 70)

        total = self.passed + self.failed
        success_rate = (self.passed / total * 100) if total > 0 else 0

        print(f"\n✅ Testes Passaram: {self.passed}")
        print(f"❌ Testes Falharam: {self.failed}")
        print(f"📈 Taxa de Sucesso: {success_rate:.1f}%")
        print(f"🎯 Total de Testes: {total}")

        if self.errors:
            print(f"\n⚠️  Erros Detectados ({len(self.errors)}):")
            for idx, error in enumerate(self.errors[:5], 1):
                print(f"\n  {idx}. {error[0]}")
                print(f"     {str(error[1])[:100]}...")

        print("\n" + "=" * 70)
        if self.failed == 0:
            print("✨ TODOS OS TESTES PASSARAM COM SUCESSO! ✨")
        else:
            print(f"⚠️  {self.failed} TESTES FALHARAM - REVISAR ACIMA")
        print("=" * 70)

    def run_all(self) -> bool:
        """Executa todos os testes"""
        print("\n🏀 BASKETBALL ANALYSIS SYSTEM - TEST RUNNER")
        print("=" * 70)

        try:
            self.run_model_tests()
            self.run_vision_tests()
            self.run_detection_tests()
            self.run_api_tests()
        except Exception as e:
            print(f"\n❌ ERRO AO EXECUTAR TESTES: {e}")
            self.failed += 1

        self.print_summary()
        return self.failed == 0


if __name__ == '__main__':
    runner = TestRunner()
    success = runner.run_all()
    sys.exit(0 if success else 1)