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

import common.MobileActions
import common.PlatformResolver
import contracts.DashboardPage
import internal.GlobalVariable

public class AndroidDashboardPage implements DashboardPage{
	
	TestObject lblBalance = PlatformResolver.objectFor("Dashboard", "lblBalance")
	TestObject btnMakePayment = PlatformResolver.objectFor("Dashboard", "btnMakePayment")
	TestObject btnLogout = PlatformResolver.objectFor("Dashboard", "btnLogout")
	
	@Override
	public String getAccountBalanceMsg() {
		return MobileActions.getText(lblBalance)
		
	}

	@Override
	public double getAccountBalance() {
		String message = getAccountBalanceMsg()
		String match = message.find(/-?\d+(\.\d+)?/)
		BigDecimal balance = match?.toBigDecimal()
		return balance
	}

	@Override
	public void tapMakePayment() {
		MobileActions.tap(btnMakePayment)
		
	}

	@Override
	public void tapLogout() {
		MobileActions.tap(btnLogout)
		
	}
	
	

}
