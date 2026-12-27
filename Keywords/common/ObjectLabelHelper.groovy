package common

import static com.kms.katalon.core.checkpoint.CheckpointFactory.findCheckpoint
import static com.kms.katalon.core.testcase.TestCaseFactory.findTestCase
import static com.kms.katalon.core.testdata.TestDataFactory.findTestData
import static com.kms.katalon.core.testobject.ObjectRepository.findTestObject
import static com.kms.katalon.core.testobject.ObjectRepository.findWindowsObject

import com.kms.katalon.core.annotation.Keyword
import com.kms.katalon.core.checkpoint.Checkpoint
import com.kms.katalon.core.cucumber.keyword.CucumberBuiltinKeywords as CucumberKW
import com.kms.katalon.core.llm.keyword.LlmKeywords as LLM
import com.kms.katalon.core.mobile.keyword.MobileBuiltInKeywords as Mobile
import com.kms.katalon.core.model.FailureHandling
import com.kms.katalon.core.testcase.TestCase
import com.kms.katalon.core.testdata.TestData
import com.kms.katalon.core.testobject.TestObject
import com.kms.katalon.core.webservice.keyword.WSBuiltInKeywords as WS
import com.kms.katalon.core.webui.keyword.WebUiBuiltInKeywords as WebUI
import com.kms.katalon.core.windows.keyword.WindowsBuiltinKeywords as Windows
import com.kms.katalon.core.util.KeywordUtil

import internal.GlobalVariable

public class ObjectLabelHelper {
	
	@Keyword
	static String getLabel(String key) {
		if (GlobalVariable.G_UILabels == null || GlobalVariable.G_UILabels.isEmpty()) {
			loadLabels()
		}

		if (!GlobalVariable.G_UILabels.containsKey(key)) {
			Mobile.comment("Label key '${key}' not found in Excel data file.")
			return ''
		}

		return GlobalVariable.G_UILabels[key]
	}

	private static synchronized void loadLabels() {
		// Double-check locking ensures thread safety for parallel suite execution
		if (GlobalVariable.G_UILabels != null && !GlobalVariable.G_UILabels.isEmpty()) {
			return
		}

		TestData excelData = findTestData('Data Files/ObjectData')
		String platform = GlobalVariable.G_platform
		String language = GlobalVariable.G_Language
		Map<String, String> labelMap = [:]

		for (int row = 1; row <= excelData.getRowNumbers(); row++) {
			if (excelData.getValue('platform', row)?.trim().toLowerCase() != platform.toLowerCase()){
				continue
			}
			String key = excelData.getValue('screen_name', row)?.trim() + '/' + excelData.getValue('object_name', row)?.trim()
			String value = excelData.getValue("label_${language.toLowerCase()}", row)?.trim()
			if (key) {
				labelMap[key] = value
			}
		}

		GlobalVariable.G_UILabels = labelMap
		Mobile.comment("Loaded ${labelMap.size()} labels for platform '${platform}' and language '${language}'.")
		Mobile.comment("Labels: ${labelMap}")
	}

}
