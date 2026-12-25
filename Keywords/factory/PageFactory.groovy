package factory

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

import contracts.DashboardPage
import contracts.LoginPage
import internal.GlobalVariable
import pages.android.AndroidDashboardPage
import pages.android.AndroidLoginPage
import pages.ios.IOSDashboardPage
import pages.ios.IOSLoginPage

public class PageFactory {
	
	static LoginPage loginPage(String platform) {
		switch(platform.toLowerCase()) {
			case 'android': return new AndroidLoginPage()
			case 'ios': return new IOSLoginPage()
			default: throw new IllegalArgumentException("Unsupported platform: " + platform)
		}
	}
	
	static DashboardPage dashboardPage(String platform) {
		switch(platform.toLowerCase()) {
			case 'android': return new AndroidDashboardPage()
			case 'ios': return new IOSDashboardPage()
			default: throw new IllegalArgumentException("Unsupported platform: " + platform)
		}
	}

}
