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

import internal.GlobalVariable

public class PlatformResolver {
	
	static TestObject objectFor(String screen, String objectName) {
		String platform = GlobalVariable.G_platform
		String language = GlobalVariable.G_Language
		if(!platform.toLowerCase() in ['android', 'ios']) {
			throw new IllegalArgumentException("Unsupported platform: ${platform}")
		}
		String appName = GlobalVariable.G_AppName
		String path = "Object Repository/${appName}/${platform}/${screen}/${objectName}"
		String key = "${platform}/${screen}/${objectName}"
		String label = ObjectLabelHelper.getLabel(key)
		TestObject object = findTestObject(path, [('label') : label])
		if(object == null) {
			throw new IllegalArgumentException("TestObject not found at path: ${path}")
		}
		return object
	}

}
