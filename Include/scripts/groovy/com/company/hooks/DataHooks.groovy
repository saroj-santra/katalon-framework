package com.company.hooks

import static com.kms.katalon.core.checkpoint.CheckpointFactory.findCheckpoint
import static com.kms.katalon.core.testcase.TestCaseFactory.findTestCase
import static com.kms.katalon.core.testdata.TestDataFactory.findTestData
import static com.kms.katalon.core.testobject.ObjectRepository.findTestObject

import com.kms.katalon.core.checkpoint.Checkpoint as Checkpoint
import com.kms.katalon.core.model.FailureHandling as FailureHandling
import com.kms.katalon.core.testcase.TestCase as TestCase
import com.kms.katalon.core.testdata.TestData as TestData
import com.kms.katalon.core.testobject.TestObject as TestObject

import com.kms.katalon.core.webservice.keyword.WSBuiltInKeywords as WS
import com.kms.katalon.core.webui.keyword.WebUiBuiltInKeywords as WebUI
import com.kms.katalon.core.mobile.keyword.MobileBuiltInKeywords as Mobile

import internal.GlobalVariable
import io.cucumber.java.After
import io.cucumber.java.Before
import io.cucumber.java.Scenario
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.atomic.AtomicInteger
import com.kms.katalon.core.annotation.BeforeTestCase
import com.kms.katalon.core.annotation.BeforeTestSuite
import com.kms.katalon.core.annotation.AfterTestCase
import com.kms.katalon.core.annotation.AfterTestSuite
import com.kms.katalon.core.context.TestCaseContext
import com.kms.katalon.core.context.TestSuiteContext

class DataHooks {
    // 1. Thread-safe storage for Catalog / Entity data (replace with TDS API later)
    private static final ThreadLocal<Map<String, String>> threadCatalogData = ThreadLocal.withInitial { [:] }

    // 2. Thread-safe storage for Multilingual Scenario data
    private static final ThreadLocal<Map<String, String>> threadScenarioData = ThreadLocal.withInitial { [:] }

    // Round-robin counters per category so parallel threads get distinct accounts
    private static final ConcurrentHashMap<String, AtomicInteger> categoryCounters = new ConcurrentHashMap<>()

    static Map<String, String> getCatalogData() {
        return threadCatalogData.get()
    }

    static String getLocalizedText(String key) {
        String text = threadScenarioData.get()[key]
        if (text == null) {
            throw new IllegalArgumentException("Missing localized key '${key}' for language '${GlobalVariable.G_Language}'")
        }
        return text
    }

    @Before
    public void loadSeparateExcelSources(Scenario scenario) {
        Collection<String> tags = scenario.getSourceTagNames()
        String activeLang = (GlobalVariable.G_Language ?: 'en')

        // --- SOURCE 1: Catalog Entity Data (UserCatalog.xlsx) ---
        String catalogTag = tags.find { it.startsWith('@Catalog:') }
        String userTypeTag = tags.find { it.startsWith('@UserType:') }

        if (catalogTag && userTypeTag) {
            String catalogPath = catalogTag.replace('@Catalog:', '').trim()
			if (catalogPath.startsWith('Data-Files')) {
				catalogPath = catalogPath.replace('Data-Files', 'Data Files')
			}
            String requestedCategory = userTypeTag.replace('@UserType:', '').trim()

            TestData catalogSheet = findTestData(catalogPath)
            List<Map<String, String>> matchingRows = []

            for (int row = 1; row <= catalogSheet.getRowNumbers(); row++) {
                if (catalogSheet.getValue('category', row)?.trim()?.equalsIgnoreCase(requestedCategory)) {
                    Map<String, String> rowMap = [:]
                    catalogSheet.getColumnNames().each { String col ->
                        rowMap[col] = catalogSheet.getValue(col, row)
                    }
                    matchingRows.add(rowMap)
                }
            }

            if (matchingRows.isEmpty()) {
                throw new IllegalStateException("No catalog rows found for category: '${requestedCategory}' in ${catalogPath}")
            }

            // Atomically pick the next matching row in round-robin order for parallel safety
            AtomicInteger counter = categoryCounters.computeIfAbsent(requestedCategory) { new AtomicInteger(0) }
            int selectedIndex = counter.getAndIncrement() % matchingRows.size()
            threadCatalogData.set(matchingRows[selectedIndex])
        }

        // --- SOURCE 2: Multilingual Scenario Data (ScenarioMessages.xlsx) ---
        String scenarioDataTag = tags.find { it.startsWith('@ScenarioData:') }
        if (scenarioDataTag) {
            String scenarioPath = scenarioDataTag.replace('@ScenarioData:', '').trim()
			if (scenarioPath.startsWith('Data-Files')) {
				scenarioPath = scenarioPath.replace('Data-Files', 'Data Files')
			}
            TestData langSheet = findTestData(scenarioPath)

            Map<String, String> localizedMap = [:]
            for (int row = 1; row <= langSheet.getRowNumbers(); row++) {
                String key = langSheet.getValue('scenario_key', row)?.trim()
                if (key) {
                    localizedMap[key] = langSheet.getValue(activeLang, row)
                }
            }
            threadScenarioData.set(localizedMap)
        }
    }

    @After
    public void cleanup() {
        threadCatalogData.remove()
        threadScenarioData.remove()
    }
}