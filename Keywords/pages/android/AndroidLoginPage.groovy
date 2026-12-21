package pages.android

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

import common.PlatformResolver
import contracts.LoginPage
import internal.GlobalVariable

public class AndroidLoginPage implements LoginPage {
	
	final String platform = 'Android'
	TestObject txtUsername = PlatformResolver.objectFor(platform, 'Login', 'inputUsername')
	TestObject txtPassword = PlatformResolver.objectFor(platform, 'Login', 'inputPassword')
	TestObject btnLogin = PlatformResolver.objectFor(platform, 'Login', 'buttonLogin')

	@Override
	public void login(String username, String password) {
		Mobile.setText(txtUsername, username, 0)
		Mobile.setText(txtPassword, password, 0)
		Mobile.tap(btnLogin, 0)
	}

}
